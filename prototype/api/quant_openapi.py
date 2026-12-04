"""Export the Quant client contract from the registered FastAPI routes."""

import json
import os


def _schemas(value):
    if isinstance(value, dict):
        if (ref := value.get("$ref")) and ref.startswith("#/components/schemas/"):
            yield ref.rsplit("/", 1)[1]
        for child in value.values():
            yield from _schemas(child)
    elif isinstance(value, list):
        for child in value:
            yield from _schemas(child)


def main():
    os.environ["FUNDA_STUDIO"] = "1"
    from prototype.api.main import app

    full = app.openapi()
    paths = {path: value for path, value in full["paths"].items()
             if path.startswith("/api/students/{sid}/")
             and any(part in path for part in ("/arena/mental-maths", "/mock", "/studio/"))}
    full["info"]["description"] = (
        "For GRE Quant use GRE_QUANT as goal. GET the blueprint, POST the attempt, PUT current-section answers, "
        "POST advance to end section one and POST submit to finish. GRE difficulty bands are Funda's estimates. "
        "A finished mock may include wrong_items with "
        "item_id and teaching_sources. Arena M21 uses GET for summary/state, POST to start and POST action with "
        "a zero-based step and option index (null skips). For M5, pass the returned page to turn_url. For Studio "
        "M20, pick a market_making task, create a project, POST its market and send integer-tick quotes to market/quote. "
        "The first completed round per scenario contributes code-checked mastery evidence. "
        "For M22, pick a proof_problem task, create a project and submit working as answer and the exact value as "
        "artefact.final_answer. Studio must be enabled for those routes."
    )
    schemas = full["components"]["schemas"]
    needed = set()
    pending = list(_schemas(paths))
    while pending:
        name = pending.pop()
        if name not in needed:
            needed.add(name)
            pending.extend(_schemas(schemas[name]))
    print(json.dumps({**full, "paths": paths,
                      "components": {"schemas": {name: schemas[name] for name in sorted(needed)}}}, indent=2))


if __name__ == "__main__":
    main()
