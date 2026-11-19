# Voice TTS demo (spike)

Voice-only demo for comparing four CPU text-to-speech models on a live spoken conversation:
Indus Pocket TTS, Kokoro-82M, Supertonic 3 and Mithi v1 Flash. Four modes: English, Indian English,
Hindi, Hinglish. A page shows live CPU, RAM, image size and latency for the running process.

This is a spike for choosing a voice model. It is **not** submission code: it calls OpenRouter directly
(not through LiteLLM), the browser's speech recognition sends audio to the browser vendor, and the image
build downloads weights from Hugging Face. All of that breaks PS section 5, so none of it ships as is.

## Run

```bash
hf download Indus-Labs/indus-pocket-tts --local-dir indus-pocket-tts
hf download Oomni/mithi-v1-flash --local-dir mithi-v1-flash --exclude "samples/*" --exclude "assets/*"
cp .env.example .env   # then set OPENROUTER_API_KEY
```

```powershell
./run-docker.ps1
```

Open http://localhost:7860 in Chrome or Edge. Speech recognition needs Chrome or Edge.

## Using it

- **Left sidebar:** 16 combinations (4 languages × 4 models), grouped by language with Hinglish first. Clicking one loads that model, says a short hello in that language, then starts listening. A green dot marks models already in memory; tags show which combinations suit which model.
- **Hinglish tuning** (bottom of the sidebar), for English words inside Hindi:
  - *English words are written in:* Latin letters (default) or Devanagari. Devanagari asks the LLM to spell every word, English ones too, in Hindi script, so the Hindi-trained voices say them in their own accent.
  - *Indus: steadier voice:* lowers Indus's sampling temperature (0.3) so words come out more consistently.
  - *Mithi: English words through the English path:* Mithi reads each English run with its English phonemiser and each Hindi run with its Hindi one, then joins them.

## Notes

- Indus is the only model that streams audio, and it was trained on Hindi and Hinglish. The other three wait for a chunk of text to finish.
- Only Mithi and Indus have Indian voices. Kokoro and Supertonic have no Indian-English voice.
- Threads per model are set in `tts_engines.py` (`TTS_THREADS_<MODEL>` overrides them). Image is about 3.3 GB with all four models.
- Supertonic 3 weights are OpenRAIL-M, Indus is CC-BY-4.0, Mithi and Kokoro are Apache-2.0.
