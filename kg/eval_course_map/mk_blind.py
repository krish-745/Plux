import json, sys
import os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import data
D = data.build(); cs = data.pick_courses(D); sp = data.split_of(D, cs)
json.dump([{"id": c, "graph": D["courses"][c]["graph"], "name": D["courses"][c]["name"],
            "topics": [{"id": t, "name": D["topics"][t]["name"]} for t in D["course_topics"][c]]} for c in cs],
          open(f"{H}/courses_blind.json", "w"), indent=1)
json.dump(sp, open(f"{H}/split.json", "w"))
print(len(cs))
