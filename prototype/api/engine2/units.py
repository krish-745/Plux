"""Practice units use home-course, canonical skills grouped within a topic."""

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import re


def unit_id(members) -> str:
    return sha256(",".join(sorted(members)).encode()).hexdigest()


@dataclass(frozen=True)
class Unit:
    id: str
    name: str
    members: tuple[str, ...]
    item_ids: tuple[str, ...]


def syllabus_key(skill_id: str) -> list:
    return [int(part) if part.isdecimal() else part for part in re.split(r"(\d+)", skill_id)]


def build(skills, questions) -> dict[str, Unit]:
    by_topic = defaultdict(list)
    for skill, topic, topic_name, name in skills:
        by_topic[(topic, topic_name)].append((skill, name))
    items = defaultdict(set)
    for skill, question in questions:
        items[skill].add(question)

    out = {}
    for (_, topic_name), group in sorted(by_topic.items()):
        chunks, members, bank = [], [], set()
        for skill, name in sorted(group, key=lambda skill: syllabus_key(skill[0])):
            members.append((skill, name))
            bank.update(items[skill])
            if len(bank) >= 5 or len(members) == 6:
                chunks.append((members, bank))
                members, bank = [], set()
        if members:
            if chunks:
                chunks[-1][0].extend(members)
                chunks[-1][1].update(bank)
            else:
                chunks.append((members, bank))
        for members, bank in chunks:
            ids = tuple(skill for skill, _ in members)
            first, last = members[0][1], members[-1][1]
            name = first if len(members) == 1 else f"{topic_name} · {first} / {last}"
            unit = Unit(unit_id(ids), name, ids, tuple(sorted(bank)))
            out.update(dict.fromkeys(ids, unit))
    return out
