"""Plux v2, the agent (T050, ported onto the base by T108). A library inside the prototype API: the base's app, the
base's student ids, the base's model door and memory rules.

Files follow 04h §1: lanes, tools, claims, calls (its rows in the base registry), door (a step through the base's
model door), agent (the turn loop), router (POST /api/plux/turn). The evals reach it only through port.py
(evals/plux/port.py names its functions).
"""
