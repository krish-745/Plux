"""Grade an original GS prelims item by its known answer."""


def grade(item, answer):
    return int(type(answer) is int and answer == reference(item))


def reference(item):
    return item["key"]
