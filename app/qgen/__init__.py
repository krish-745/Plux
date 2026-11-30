"""Question generation with an LLM judge (docs/architecture/question-generation/README.md).

The LLM writes items and judges what code can't check. Code does retrieval, shuffling, key checks, numeric
recomputation, duplicate and leak checks, vote counting, acceptance and difficulty calibration.
One model only: every call uses LLM_MODEL through the prototype's model door. Roles differ by prompt, input,
perturbation and reasoning effort, never by model (no QGEN_* model variables).
"""
