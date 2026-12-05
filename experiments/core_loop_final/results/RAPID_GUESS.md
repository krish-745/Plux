# Rapid-guess rule on ASSISTments 2012-13 (aggregates only)

Rule: rapid_guess(active_ms=ms_first_response, expected_ms=problem median of correct first tries, first_correct, c) with rapid_ratio=0.15, rapid_min_ms=2000, rapid_guess_floor=0.1. c = 0.25 for choose_1, else 0.02.

- Rows read: 6,123,270. Problems with an expected time: 91,478.
- Binary first tries scored: 5,852,249. First-try accuracy: 68.9%.
- Flagged as rapid guesses: 150,702 (2.6%).
- Accuracy of flagged: 17.0%. Accuracy of unflagged: 70.2%.
- Multiple choice (choose_1): 1,794,521 scored, 3.0% flagged.
- Open (other types): 4,057,728 scored, 2.4% flagged.
- Fast open first tries (under the threshold, any outcome): 132,068. Flagged 96,807, not flagged 35,261.
- Fast open answers not flagged, accuracy: 100.0%. Fast right answers are not flagged by design, so this is the right-answer share of that group.

Caveats: expected_ms is built from the same data it is tested on, and first tries are read from the `correct` column only. Fast wrong answers are flagged regardless of item type, so flagged accuracy is below first-try accuracy by construction.
