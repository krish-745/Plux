"""T9 (Part 5 v3 §5.10): output quality of the Professor's voice. Synthesises 40 tutoring sentences (20 English with
course names and numbers spelled out, as speakable() sends them; 20 Hinglish in Devanagari) to WAV files with the
shipped model, and writes a manifest for the two human steps that score them:

1. Intelligibility: transcribe the WAVs back with Whisper large-v3 on a team machine (offline, never shipped) and compare
   characters with the text; bar 0.80 (the model card reports 0.83 on its own domain).
2. Listening: three teammates score each clip 1 to 5; bar a mean of 3.5. Record scores in scores.csv beside the WAVs.
If English fails either bar, run Mithi v1 Flash on the same set (that reopens licence question S2).

Run inside the voice container, where the model is:
    docker compose -f prototype/compose.yaml cp evals/speech/tts_quality.py voice:/tmp/
    docker compose -f prototype/compose.yaml exec -w /tmp voice python tts_quality.py /tmp/tts_quality
    docker compose -f prototype/compose.yaml cp voice:/tmp/tts_quality evals/out/tts_quality
"""

from __future__ import annotations

import json
import sys
import time
import wave
from pathlib import Path

EN = [
    "Your next step is Data Structures, C S X zero six, about forty five minutes.",
    "Stacks are last in, first out: you push onto the top and pop from the top.",
    "A queue is first in, first out, like a line at the canteen.",
    "Your plan is on version twelve, and three point five hours are left this week.",
    "Proven means two passes on different questions and a steady run.",
    "Binary search halves the range each step, so it takes about log n steps.",
    "Dropping this course also moves Mathematics, M A two zero four, to semester six.",
    "You have twelve hours a week, and four of them go to recursion this week.",
    "A heap keeps the smallest item on top, so you can take it out quickly.",
    "Dynamic programming stores answers to smaller problems so you don't solve them twice.",
    "To confirm: set your weekly hours to eight. Say confirm, or tap Confirm.",
    "Done. Your weekly hours are eight now. Say undo to put it back.",
    "Graph traversal visits every node once, either breadth first or depth first.",
    "A hash table finds an item in about one step on average.",
    "Sorting a thousand items with merge sort takes about ten thousand comparisons.",
    "Okay, nothing changed.",
    "This one is yours to decide on the card.",
    "First try, no hint. That one's yours.",
    "The formula is on screen; it says the cost grows with the square of n.",
    "Two things are waiting. One: set your hours to ten. Two: put back the goal change.",
]
HI = [
    "आपका अगला कदम डेटा स्ट्रक्चर्स है, लगभग पैंतालीस मिनट।",
    "स्टैक में जो आखिर में आता है, वो पहले निकलता है।",
    "आपकी plan अब version बारह पर है।",
    "इस हफ्ते आपके पास बारह घंटे हैं।",
    "Recursion में एक base case ज़रूरी है, वरना function रुकता नहीं।",
    "Binary search हर step में range को आधा कर देता है।",
    "Queue में जो पहले आता है, वो पहले जाता है।",
    "ठीक है, कुछ नहीं बदला।",
    "Confirm करने के लिए confirm बोलिए, या Confirm दबाइए।",
    "हो गया। अब आपके हफ्ते के घंटे आठ हैं।",
    "Heap में सबसे छोटी चीज़ हमेशा ऊपर रहती है।",
    "Dynamic programming छोटे हिस्सों के जवाब याद रखता है।",
    "आपका goal अब software engineer है।",
    "ये फैसला card पर आपको खुद करना है।",
    "पहली बार में सही, बिना hint के।",
    "Graph में हर node एक बार visit होता है।",
    "Hash table में चीज़ जल्दी मिल जाती है।",
    "Merge sort दो हिस्सों को जोड़ते हुए sort करता है।",
    "दो चीज़ें बाकी हैं। पहली, घंटे दस करना।",
    "Formula screen पर है।",
]


def main(out_dir: str) -> int:
    sys.path.insert(0, "/srv")
    import app

    app._load()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, (text, lang) in enumerate([(t, "en") for t in EN] + [(t, "hi") for t in HI], 1):
        t0 = time.perf_counter()
        first, pcm = None, bytearray()
        for chunk in app._speak.stream(app._model, app._voice, text, normalize_text=(lang == "hi")):
            if first is None:
                first = time.perf_counter() - t0
            pcm += app._pcm16(chunk)
        total = time.perf_counter() - t0
        name = f"{i:02d}_{lang}.wav"
        with wave.open(str(out / name), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(bytes(pcm))
        dur = len(pcm) / 2 / 24000
        rows.append({"file": name, "lang": lang, "text": text, "audio_s": round(dur, 2),
                     "first_audio_ms": round((first or 0) * 1000), "real_time_x": round(dur / total, 2)})
        print(f"{name}: {dur:.1f} s, first audio {rows[-1]['first_audio_ms']} ms, {rows[-1]['real_time_x']}x")
    (out / "manifest.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "scores.csv").write_text("file,listener,score_1_to_5,whisper_char_accuracy\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/tts_quality"))
