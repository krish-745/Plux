"""Question template registry covering all 120 added L3 skills across 7 courses."""

from . import csx02, csx03, csx06, csx07_extra, csx11, csx16, csx19

TEMPLATES = {
    **csx02.SKILLS,
    **csx03.SKILLS,
    **csx06.SKILLS,
    **csx07_extra.SKILLS,
    **csx11.SKILLS,
    **csx16.SKILLS,
    **csx19.SKILLS,
}

__all__ = ["TEMPLATES"]
