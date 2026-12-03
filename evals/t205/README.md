# T205 transcript reader eval (made-up data only)

`python evals/t205/make_fakes.py` draws 20 invented transcripts in 4 layouts (10 clean PDFs, 10 tilted, shadowed phone photos) into `files/` (git-ignored). `python evals/t205/score.py` scores fields right (code, term, credits, grade).

Result, 3 Dec, `openrouter/openai/gpt-5.6-terra`: clean PDFs 100% (bar 95%), photos 100% (bar 85%). About $0.012 and 3 to 6 s a page, so about 4 minutes for the 20 files and $0.25 in all. Credits come from the catalogue once a code matches, so the credits field is easy here.
Route: the model reads each page image through `litellm.completion` (JSON schema, temperature 0, max 4000 tokens); our code checks codes against `seed/course.csv`; the student fixes yellow rows before Confirm.
Text-only fallback (`LLM_SUPPORTS_VISION=0`): 43% on clean PDFs. It reads layouts 0 and 3 and hands layouts 1 and 2 to typing. It's a backup, not the main route.
Two real transcripts (local only, never committed): both read by the model; 24 rows for $0.012 and 49 rows for $0.025; one grade misread once (BA for AB), left to the student's check.

## Hard photos and a public check (4 Dec)
Hard made-up photos (`make_fakes.py --hard`, `score.py --set hard`), fields right: dust 100%, sideways with an EXIF tag 100%, upside down 100%, very dark 99%, sideways 90° 87.5%, sideways 270° 83%, heavy blur 27.5%, 600 px with a filter 21.4%. Blur and low resolution also produce invented rows.
Public check on real phone photos (`public_cord.py`, CORD v2 receipts, 8 upright and 4 sideways, $0.10): upright prices, counts and totals are right whenever items come back; the model autocorrects spellings ("CHIKEN" to "CHICKEN") and once returned no items. Sideways photos misread names ("Y.B.BAT" to "Y.B.94"), so turning sideways pages upright before the read is worth doing.
