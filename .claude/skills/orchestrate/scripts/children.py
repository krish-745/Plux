"""Print names of live child terminals of the given parent id, from `hc ls --json` on stdin."""
import json, sys

parent = sys.argv[1] if len(sys.argv) > 1 else ""
data = json.load(sys.stdin)
items = data.get("terminals", data) if isinstance(data, dict) else data


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n.get("children", []) or [])


for t in walk(items):
    if t.get("state") == "live" and (not parent or t.get("parent") == parent):
        print(t.get("name") or t.get("address"))
