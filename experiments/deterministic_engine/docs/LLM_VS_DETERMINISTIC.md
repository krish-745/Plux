# LLM or deterministic, feature by feature

The rule: the LLM never decides what is feasible, valid or true about a student. It reads free text into a fixed schema, picks tags offline from a shortlist, and puts plan facts into words. Everything that decides is deterministic code, and every LLM output passes a deterministic check before it is used.

| Feature | Who does it | Why | The check on it | When no model is set |
| --- | --- | --- | --- | --- |
| Goal from free text ("SDE in 2 years") | LLM (`app/llm/parse.py`) | Students phrase goals in endless ways; matching aliases alone misses most of them | Goal and skill ids are enums built from the graph; Pydantic re-validates; one retry; then a clarifying question, never a guess | Keyword parser: alias and fixed-phrase matches only |
| Student rules from free text ("no 8am classes") | LLM | Same reason; "no 8am" means "nothing starting before 9", which takes reading | Kind enum, exactly the fields each kind needs, course codes from an enum; one retry; then a question | Keyword parser for the fixed phrasings |
| Unknown course code in the text | Deterministic guard, before any LLM call | Closed world: a code not in the data must never reach the planner or the output | Regex against the catalogue; the code is not echoed back | Same |
| Course, module and resource tags to skills | LLM picks from an embedding shortlist, offline only (`app/tagging.py`) | Reading a syllabus line and naming the skill it teaches is judgement; doing it at request time would make plans depend on a model call | Picks must come from the shortlist enum; cached by content hash; seed, manual and rejected tags always win; auto tags below 0.5 never reach the planner | Keyword overlap shortlist, top matches above a threshold |
| Mastery from evidence | Deterministic (`app/student_state.py`) | It must be reproducible and explainable to the student; claims never count | Unit tests | Same |
| Pruning candidates | Deterministic (`app/planner/problem.py`) | Each prune has a stated reason the student can be shown | Planner tests | Same |
| Choosing courses and terms | CP-SAT (`app/planner/`) | Prerequisites, credits, slots and rules are hard constraints; a solver satisfies them or proves it can't; an LLM can do neither | The independent validator | Same |
| Same input, same plan | CP-SAT settings and canonical JSON | Reproducibility is a requirement, and LLM sampling isn't reproducible | Byte-identical tests across processes and databases | Same |
| Why no plan exists | QuickXPlain over CP-SAT groups (`app/planner/conflicts.py`) | A minimal set of clashing rules is a provable fact; a model's guess at the cause could be wrong | Minimality property test; each repair re-solved | Same |
| Checking a plan | Independent validator (`app/validator/`) | A second, separate computation must agree before anything is shown | Perturbation and property tests; no imports from the planner | Same |
| Re-planning after new evidence | Deterministic (`app/service.py`) | Freezing the past and re-solving the rest are state changes that must be exact | Replan tests, diff tests | Same |
| Plan narrative | LLM (`app/llm/explain.py`) | Warm, readable prose is where a model helps and where a mistake costs least | Written from a facts JSON only; every code and number must appear in the facts; one retry; then a template | Template from the same facts |
| Infeasibility narrative | LLM | Same | Same | Template |
| Closed world on every output | Deterministic (`app/pipeline.py`) | One last net under all of the above | Any code token outside the catalogue raises before a result leaves the pipeline | Same |

LLM calls per request (counted by `count_llm_calls`): planning from free text costs 3 (goal, rules, narrative), plus at most 1 retry each. With no model: 0. Tagging makes its calls offline, never per request.
