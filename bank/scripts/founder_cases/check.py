"""Score the choice by stable ID. The justification is reviewed separately."""


def matches_decision(case, choice):
    return choice == case["expert"]["decision"]
