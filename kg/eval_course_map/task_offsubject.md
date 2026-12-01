# Task: write off-subject and near-subject courses (a blind test set)

You are helping test a system that maps a new course's topics to the skills of an existing curriculum. Work ONLY in
this folder. Do not read any other folder, and do not open the repository. Do not call the network.

The curriculum has three graphs. Each graph also uses a shared `common` graph (first-year maths, physics, chemistry,
programming basics, communication).
- `cs`: computer science and AI/data (algorithms, systems, networks, databases, machine learning, security, theory).
- `me`: mechanical engineering (thermodynamics, fluid mechanics, solid mechanics, machines, manufacturing, materials, controls).
- `econ`: economics (micro, macro, econometrics, public policy, finance, development, game theory).

Write 36 invented courses in `offsubject.json`, 12 per graph (cs, me, econ). For each graph write:
- 6 `clear` courses: subjects with NOTHING in common with that graph or the common graph (for cs and me and econ
  examples: Pottery and Ceramics, Marine Biology, Criminal Law, Classical Indian Dance, Medieval European History,
  Culinary Arts). Do not reuse these exact examples; invent others across arts, law, life sciences, humanities, sport.
- 6 `near` courses: real engineering or science subjects that belong to ANOTHER graph or to no graph, so they would
  not fit this graph's skills (for example for `cs`: Fluid Mechanics, Microeconomics of Labour, Organic Chemistry
  lab practice; for `me`: Compiler Design, Behavioural Economics; for `econ`: Thermodynamics, Operating Systems).
  Make sure NONE of the 6 contains a topic that a student in that graph would already learn there. If in doubt, pick
  a different course.

Each course has 4 to 6 topics. Each topic has a short name and a one-sentence description (12 to 30 words).
Output: `offsubject.json`, a JSON list of
`{"id": "OFF_<graph>_<n>", "graph": "<cs|me|econ>", "kind": "clear"|"near", "name": "...", "topics": [{"id": "OFF_<graph>_<n>_t<k>", "name": "...", "desc": "..."}]}`

Then check the file with Python: valid JSON, 36 courses, 12 per graph, 6 clear and 6 near per graph, ids unique,
descriptions 12 to 30 words. Fix any problem. Finish by printing `DONE offsubject` and the counts.
