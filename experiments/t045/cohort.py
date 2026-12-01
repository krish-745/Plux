from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

UNMAPPED_GOALS = {
    "quant": "Quant",
    "undecided": "Undecided",
    "robotics_hardware": "Robotics hardware",
    "medical_pg": "Medical postgraduate studies",
    "family_business": "Family business",
}
GOAL_IDS = {kind: f"GOAL_{kind.upper()}" for kind in UNMAPPED_GOALS}


def add_goals(seed):
    for kind, name in UNMAPPED_GOALS.items():
        seed["goals"].append(dict(id=GOAL_IDS[kind], name=name, targets={}, weights={}, milestones=[]))


def adapt_profile(profile, kg, card_leaves):
    from experiments.prototype_1 import realdata
    from experiments.prototype_1.schemas import StudentProfile

    constraints = profile["constraints"]
    hours = constraints["hours_per_week"]
    if hours["value"] is None:
        default = StudentProfile.model_fields["weekly_hours_available"].default
        profile = {**profile, "constraints": {**constraints, "hours_per_week": {**hours, "value": default}}}
    with patch.dict(realdata.TYPE_GOAL, {**GOAL_IDS, None: GOAL_IDS["undecided"],
                                         "data_analytics": realdata.TYPE_GOAL["ai_engineer"]}):
        return realdata.profile_dict(profile, kg, card_leaves)


def dev_path(path: Path) -> Path:
    if ".heldout" in str(path).casefold():
        raise ValueError(".heldout paths are forbidden")
    resolved = path.resolve()
    if ".heldout" in str(resolved).casefold():
        raise ValueError(".heldout paths are forbidden")
    return resolved


class Cohort:
    def __init__(self, root: Path):
        root = dev_path(root)
        self.paths = {}
        smoke_ids = []
        for directory, expected in ((root, 63), (root / "cohort150", 69)):
            hidden = dev_path(directory / "hidden")
            profiles = {}
            for sub in ("named", "profiles"):
                for profile in dev_path(directory / sub).glob("*.yaml"):
                    if profile.stem in profiles:
                        raise ValueError("duplicate visible dev profile")
                    profiles[profile.stem] = dev_path(profile)
            files = sorted(hidden.glob("*.yaml"))
            if len(files) != expected or {path.stem for path in files} != profiles.keys():
                raise ValueError(f"expected {expected} paired visible and hidden dev profiles")
            smoke_ids.append(files[0].stem)
            for path in files:
                if path.stem in self.paths:
                    raise ValueError("duplicate dev ID across cohorts")
                self.paths[path.stem] = (profiles[path.stem], dev_path(path))
        self.ids = tuple(sorted(self.paths))
        self.smoke_ids = tuple(sorted(smoke_ids))

    def validate(self, ids, *, smoke=False):
        expected = self.smoke_ids if smoke else self.ids
        if tuple(sorted(ids)) != expected:
            raise ValueError("run set differs from the dev manifest")

    def select(self, smoke_size=None):
        if smoke_size not in (None, 2):
            raise ValueError("smoke must use exactly two dev profiles")
        ids = self.ids if smoke_size is None else self.smoke_ids
        self.validate(ids, smoke=smoke_size is not None)
        return ids

    def read(self, sid):
        from experiments.prototype_1.realdata import load_yaml

        if sid not in self.paths:
            raise ValueError("student is outside the dev manifest")
        profile_path, truth_path = self.paths[sid]
        profile, truth = load_yaml(dev_path(profile_path)), load_yaml(dev_path(truth_path))
        if profile["id"] != sid or truth["id"] != sid:
            raise ValueError("profile or hidden truth disagrees with manifest ID")
        return profile, truth
