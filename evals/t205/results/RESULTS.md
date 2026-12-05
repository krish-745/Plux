# T205 reader results, for the tech lead to check

Model: `openrouter/openai/gpt-5.6-terra` through `litellm.completion` (image in, JSON schema, temperature 0, max 4000 tokens). The images are prepared by `to_images` in `prototype/api/transcript_read.py`. Only made-up and public data is here. The two real transcripts we tried are never committed.

## 1. Made-up transcripts, 4 layouts (3 Dec)
`python evals/t205/make_fakes.py && python evals/t205/score.py`. Fields scored: code, term, credits and grade.

| Set | Fields right | Bar | Cost | Time per file |
|---|---|---|---|---|
| 10 clean PDFs | 100% | 95% | $0.131 | 3 to 6 s |
| 10 phone-style photos | 100% | 85% | $0.117 | 3 to 5 s |
| Text-only fallback, 10 PDFs | 43% | (backup) | $0 | under 0.1 s |

## 2. Hard made-up photos, 8 kinds × 3 layouts (4 Dec)
`python evals/t205/make_fakes.py --hard && python evals/t205/score.py --set hard`

| Kind | Fields right | Extra rows read |
|---|---|---|
| dust (specks, scratches, grain) | 100% | 0 |
| exif (stored sideways with a phone EXIF tag) | 100% | 0 |
| rot180 (upside down) | 100% | 0 |
| lowlight (very dark, noisy) | 99% | 0 |
| rot90 (sideways) | 87.5% | 3 |
| rot270 (sideways) | 83% | 3 |
| blur (heavy) | 27.5% | 12 |
| lowres_filter (600 px, warm filter, JPEG 30) | 21.4% | 16 |

## 3. Public real phone photos: CORD v2 receipts (4 Dec)
`python evals/t205/public_cord.py --n 8` and `--n 4 --rotate 90`. Data comes from naver-clova-ix/cord-v2 (test split) through the Hugging Face rows API.

`cord/` holds the dataset's labels (`NNN.gt.json`) and the model's saved replies (`NNN.read0.json` upright, `NNN.read90.json` sideways), so the scores can be checked without spending credit. The images aren't committed; the script downloads them again.

| Run | Item names | Prices | Counts | Totals | Missing items | Extra items | Cost |
|---|---|---|---|---|---|---|---|
| 8 upright (run 1) | 71% | 93% | 9/9 | 6/8 | 0/14 | 2 | $0.049 |
| 8 upright (run 2, saved) | 50% | 79% | 9/9 | 8/8 | 3/14 | 2 | $0.023 |
| 4 sideways (saved) | 33% | 67% | 2/2 | 4/4 | 2/6 | 3 | $0.022 |

Reading the saved replies by hand:
- **Upright: the scorer is stricter than the reading.**
  - The "extra" items are add-ons, which CORD files under the main item.
  - The item number was kept in front of one name.
  - Every price and total came back right whenever items came back.
- **Real faults:**
  - The model corrects spellings ("CHIKEN" to "CHICKEN", "BLACKCOFFE" to "BLACKCOFFEE").
  - Receipt 001 came back with no items in run 2, though run 1 read all 3 right.
- **Sideways: real character misreads** ("-TICKET CP" to "-THEKEI Ep", "Y.B.BAT" to "Y.B.94").

## What this means
- **Clean PDFs and sharp, upright photos:** grades and codes read reliably.
- **Sideways, blurry and very small photos:** weak.
- **Not repeatable:** the model can read the same page differently on another run.
- **Safety net:** every row needs the student's Confirm. Unknown codes are flagged yellow, but a wrong grade that is still a real grade isn't flagged, so the student's check is what catches it.
- **Not yet measured:** accuracy on real transcripts. We have no labelled real ones.

**Next fixes, about $0.10 to test:**
1. A "copy characters exactly" instruction, against the spelling corrections
2. A local blur and small-photo check that asks for a retake
3. A second read for sideways pages, turned upright first

## Expected on real Android photos (estimate, not measured yet)
This is a forecast from the tests above. No Android photo has been scored.

| Case | Expected | Based on |
|---|---|---|
| Recent phone, good light, page flat and upright | Close to all grades right; the student's check catches a rare slip | Clean made-up photos 100%, upright CORD photos; one real phone photo read all 49 rows, sharpness about 5,000 (blur scores about 11) |
| Portrait shot saved with an EXIF tag | Fine | EXIF kind 100% |
| Dust, dirty lens, dim room | Fine | 99 to 100% |
| Screenshot of the results portal | Fine | As clean as a PDF |
| Forwarded on WhatsApp (EXIF removed, so it can arrive sideways) | About 85%, with misread names | rot90 and rot270: 83 to 87.5%; CORD sideways photos |
| Budget phone in dim light (shake blur) | Fails and makes up rows | Blur kind 27.5% |
| Taken from far away or under about 600 px | Fails | lowres_filter kind 21.4% |
| Samsung HEIC photo | Falls back to typing: PIL can't open HEIC without an extra package (not checked) | Code reading |
| Transcript longer than one page | Needs a PDF or one upload per page | The upload takes one file |

The fixes listed above target the risky rows: a second read for sideways pages, and a retake check for blurry and small photos.

**To measure it:** print a made-up transcript from `make_fakes.py` and photograph it on one or two Android phones. Take 5 or 6 shots: normal, portrait, dim light and forwarded through WhatsApp. Then score them with `score.py`. That costs about $0.06.

## The image call is always tried first (4 Dec)
The reader no longer asks LiteLLM whether the model supports vision. That flag depends on the model name. It is false or missing for 63 of 267 GPT-5 entries in LiteLLM 1.109.1, among them `azure/eu/gpt-5`, `openrouter/...` and every custom Azure deployment name, although those models read images.

Now the image call is always tried first. If it fails, the reader falls back: a clean PDF is read as text, anything else goes to typing. A 400 that says the model can't take images is remembered for the life of the process, so later uploads skip the failed call; timeouts, rate limits and auth errors aren't remembered. `LLM_SUPPORTS_VISION=0` turns image reading off by hand.

Checked with one real call: `openrouter/openai/gpt-5.6-terra` (LiteLLM's flag says no) read a made-up photo by image, 4 of 4 rows, $0.011.
