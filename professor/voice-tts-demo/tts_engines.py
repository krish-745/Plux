"""Four CPU TTS engines behind one interface.

Every engine exposes: label, rate, streams, voices(mode), load(), speak(text, voice, mode) -> float32 chunks.
Modes: en (English), en-in (Indian English), hi (Hindi), hinglish.
"""
import os, re, sys, threading
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
# CPU threads per engine (override with TTS_THREADS_<ID>). Indus/Supertonic run fine on 1; Kokoro/Mithi need ~4 to keep up.
DEFAULT_THREADS = {"indus": 1, "supertonic": 1, "kokoro": 4, "mithi": 4}

MODES = {
    "en": {"label": "English", "stt": "en-US", "lang": "en"},
    "en-in": {"label": "Indian English", "stt": "en-IN", "lang": "en"},
    "hi": {"label": "Hindi", "stt": "hi-IN", "lang": "hi"},
    "hinglish": {"label": "Hinglish", "stt": "hi-IN", "lang": "hi"},
}
IS_HI = lambda mode: MODES[mode]["lang"] == "hi"


def _np(x):
    if hasattr(x, "detach"):
        x = x.detach().cpu().numpy()
    return np.asarray(x, dtype=np.float32).reshape(-1)


class Engine:
    id = label = note = ""
    rate = 24000
    streams = False
    _lock = threading.Lock()
    loaded = False
    opts = {}  # per-session tuning switches from the page: cm / steady / split

    @property
    def threads(self):
        return int(os.environ.get(f"TTS_THREADS_{self.id.upper()}", DEFAULT_THREADS[self.id]))

    def run(self, text, voice, mode):
        torch.set_num_threads(self.threads)  # global torch setting, applied right before each synth
        yield from self.speak(text, voice, mode)

    def ensure(self):
        with self._lock:
            if not self.loaded:
                self.load()
                self.loaded = True

    def voices(self, mode):  # [(id, label, preferred)]
        raise NotImplementedError


class Indus(Engine):
    id, label, streams = "indus", "Indus Pocket TTS (Hindi/Hinglish, streams)", True
    note = "Trained on Hindi/Hinglish; English is off-domain."

    def load(self):
        sys.path.insert(0, os.path.join(HERE, "indus-pocket-tts"))
        import speak
        self._speak = speak
        self.model, self.voice = speak.load(int8=True, threads=self.threads)
        self._temp0 = self.model.temp

    def voices(self, mode):
        return [("inaya", "Inaya (female, Indian)", True)]

    def speak(self, text, voice, mode):
        # "steadier voice": lower sampling randomness, so words come out more consistently
        self.model.temp = 0.3 if self.opts.get("steady") else self._temp0
        for c in self._speak.stream(self.model, self.voice, text, normalize_text=IS_HI(mode)):
            yield _np(c)


class Kokoro(Engine):
    id, label = "kokoro", "Kokoro-82M"
    note = "No Indian-English voice exists; Hindi voices hf_/hm_ are available."
    EN = ("af_heart af_bella af_nicole af_sarah af_sky af_alloy af_aoede af_jessica af_kore af_nova af_river "
          "am_adam am_echo am_eric am_fenrir am_liam am_michael am_onyx am_puck bf_alice bf_emma bf_isabella bf_lily "
          "bm_daniel bm_fable bm_george bm_lewis").split()
    HI = "hf_alpha hf_beta hm_omega hm_psi".split()

    def load(self):
        from kokoro import KModel, KPipeline
        self.km = KModel(repo_id="hexgrad/Kokoro-82M").eval()
        self.pipes = {c: KPipeline(lang_code=c, repo_id="hexgrad/Kokoro-82M", model=self.km) for c in "abh"}

    def voices(self, mode):
        if IS_HI(mode):
            return [(v, f"{v} ({'female' if v[1] == 'f' else 'male'}, Hindi)", True) for v in self.HI]
        names = {"a": "American", "b": "British"}
        return [(v, f"{v} ({'female' if v[1] == 'f' else 'male'}, {names[v[0]]})", False) for v in self.EN]

    def speak(self, text, voice, mode):
        for _, _, au in self.pipes[voice[0]](text, voice=voice):
            yield _np(au)


class Supertonic(Engine):
    id, label, rate = "supertonic", "Supertonic 3", 44100
    note = "10 preset voices, no stated accent. Not streaming."
    STEPS = int(os.environ.get("SUPERTONIC_STEPS", "5"))

    def load(self):
        from supertonic import TTS
        d = os.environ.get("SUPERTONIC_DIR")
        kw = {"model_dir": d} if d else {}
        self.tts = TTS(auto_download=True, intra_op_num_threads=self.threads, inter_op_num_threads=1, **kw)
        self.styles = {}

    def voices(self, mode):
        return [(v, f"{v} ({'female' if v[0] == 'F' else 'male'})", False)
                for v in ["F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5"]]

    def speak(self, text, voice, mode):
        st = self.styles.get(voice) or self.styles.setdefault(voice, self.tts.get_voice_style(voice_name=voice))
        wav, _ = self.tts.synthesize(text, voice_style=st, lang=MODES[mode]["lang"], total_steps=self.STEPS)
        yield _np(wav)


class Mithi(Engine):
    id, label = "mithi", "Mithi v1 Flash (Indic)"
    note = "Indian-trained, 2 voices. Not streaming; slowest of the four."

    def load(self):
        sys.path.insert(0, os.path.join(HERE, "mithi-v1-flash"))
        from mithi_tts import Mithi as M
        self.m = M(os.path.join(HERE, "mithi-v1-flash"), device="cpu")

    def voices(self, mode):
        return [("satvik", "Satvik (male, Indian)", True), ("charvi", "Charvi (female, Indian)", True)]

    def speak(self, text, voice, mode):
        if self.opts.get("split") and mode == "hinglish":
            # read each English run with the English path and each Hindi run with the Hindi path
            from mithi_tts import frontend as fe
            gap = np.zeros(int(0.04 * self.rate), np.float32)
            for run in fe.LATIN_RUN.split(text):
                run = run.strip()
                if not run or not re.search(r"\w", run):
                    continue
                yield _np(self.m.synthesize(run, lang="en" if fe.LATIN_RUN.fullmatch(run) else "hi", voice=voice))
                yield gap
            return
        yield _np(self.m.synthesize(text, lang=MODES[mode]["lang"], voice=voice))


ENGINES = {e.id: e for e in (Indus(), Kokoro(), Supertonic(), Mithi())}

# Default engine/voice per mode (what the demo picks first)
DEFAULTS = {
    "en": ("kokoro", "af_heart"),
    "en-in": ("mithi", "charvi"),
    "hi": ("indus", "inaya"),
    "hinglish": ("indus", "inaya"),
}


def catalog():
    out = {"modes": {k: {"label": v["label"], "stt": v["stt"]} for k, v in MODES.items()}, "defaults": DEFAULTS, "engines": {}}
    for e in ENGINES.values():
        out["engines"][e.id] = {
            "label": e.label, "note": e.note, "threads": e.threads, "streams": e.streams, "rate": e.rate,
            "voices": {m: [{"id": i, "label": l, "pref": p} for i, l, p in e.voices(m)] for m in MODES},
        }
    return out
