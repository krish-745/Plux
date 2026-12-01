# Task: write reworded versions of real university courses (a blind test set)

You are helping test a system that maps a new course's topics to a skill list. Work ONLY in this folder. Do not read
any other folder, and do not open the repository. Do not call the network.

Input: `courses_blind.json`, 44 real courses. Each has `id`, `graph` (cs, me or econ), `name`, and `topics` (id, name).

For EACH course, write a reworded version the way a different university would write the same course:
- a different course name (same subject, other words, for example "Data Mining" -> "Knowledge Discovery from Data");
- for each topic, a different topic name AND a one-sentence description (12 to 30 words) of what the topic covers.
  Reword freely. Keep the same subject matter and the same number of topics, in the same order.
- Do not copy more than two consecutive words from the original topic name, unless it is a proper noun or a standard
  term that has no other name (for example "RSA", "Dijkstra").
- Do not add or drop subject matter. A topic that was "Clustering" stays about clustering.
- Do not use any text outside the input. Never write the words "reworded" or "original" inside a name or description.

Output: write `reworded.json`, a JSON list with one object per course, in the same order:
`{"id": "<same id>", "graph": "<same graph>", "name": "...", "topics": [{"id": "<same topic id>", "name": "...", "desc": "..."}]}`

Then check the file with Python: valid JSON, 44 courses, every topic id present once, every description 12 to 30 words.
Fix any problem. Finish by printing `DONE reword` and the counts.

## Important: Windows command-length limit (the last attempt failed on this)
Never put more than about 3,000 characters in one shell command or one file write. Work in 8 batches of 5 or 6 courses.
For each batch `k` (1..8), write `reworded_k.json` (a JSON list for just those courses, same format) with its own
small write, then validate it. Only when all 8 files are valid, merge them in order into `reworded.json` with a short
Python script that reads the 8 files (the script itself must stay short; do not paste data into it). Then run the
final check and print `DONE reword`.
