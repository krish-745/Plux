# Typed response_model on every route so shapes can be machine-checked

Area: 09-typed-response-models. Draft ticket from the contract audit, not yet in ops/tasks.

Owner (suggested, tech-pm decides): stream 7 runtime-and-platform (tech-3); stream 6 professor (tech-lead).

OpenAPI is untyped: 172 of 174 operations have no response schema (93 of 93 GET routes return no typed fields). A shape check cannot be run by a tool, so the 84 shape-gap rows in this audit were read by hand. Add `response_model` (pydantic) per route, start with the routes named in the shape-gap table of the README, then extend `scripts/contract_check.py` to compare each TS type's fields to the schema. Label: actual (reproduced against the backend): the untyped responses are read from `raw/openapi.json`.


Done when: every route in `raw/openapi.json` has a typed `response_model` (target: 0 untyped operations in the README count); `scripts/contract_check.py` fails when a TS type reads a field the schema lacks; `scripts/contract-check.sh` is green.

Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream (`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.
