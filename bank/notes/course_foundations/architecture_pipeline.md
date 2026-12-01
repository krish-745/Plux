---
id: note_course_architecture_pipeline
title: Pipeline throughput and instruction hazards
graph: cs
course_code: CSX16
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: pipeline_basics, w: 0.25}
  - {skill: performance_metrics, w: 0.15}
  - {skill: data_hazards_forwarding, w: 0.25}
  - {skill: structural_hazards, w: 0.15}
  - {skill: control_hazards_branch_prediction, w: 0.20}
sources:
  - title: Instruction pipelining
    url: https://en.wikipedia.org/wiki/Instruction_pipelining
    licence: CC BY-SA 4.0
  - title: Hazard (computer architecture)
    url: https://en.wikipedia.org/wiki/Hazard_(computer_architecture)
    licence: CC BY-SA 4.0
---

A pipeline overlaps instruction execution by dividing it into stages. An example five-stage design fetches an instruction, decodes it and reads registers, executes it, accesses data memory, and writes the result. In an ideal single-issue design, a new instruction enters every cycle and, once the pipeline fills, one instruction completes every cycle. The latency of one instruction still spans all stages. The clock period must cover the slowest stage plus stage-register overhead.

## Diagnose the hazard before adding cycles

A structural hazard occurs when two in-flight instructions need the same limited hardware in the same cycle. A single-ported memory can conflict when instruction fetch and data access need it together. Separate instruction and data access paths can avoid that specific conflict.

A data hazard occurs when an instruction depends on a result that is not ready at its point of use. Forwarding copies a result from a stage where it becomes available to a later instruction that needs it, before the normal writeback and read sequence. For a typical five-stage pipeline, ALU forwarding can handle an adjacent ALU-to-ALU dependency. An immediate load-use dependency often still needs one bubble because the loaded value arrives at the end of memory access, too late for the next instruction's execute stage that cycle.

A control hazard occurs when the next instruction address depends on an unresolved branch. A branch predictor can direct fetch down a predicted path. When it guesses wrong, the processor can discard the affected work and redirect fetch. The recovery penalty depends on when the branch is resolved and how many stages contain incorrect instructions.

## Worked example

Consider 100 instructions entering an empty five-stage single-issue pipeline. Without penalties the batch takes 100 + 4 = 104 cycles, including fill and drain. Suppose there are ten nonoverlapping load-use stalls, one cycle each, and five mispredictions costing two cycles each. The total is 104 + 10 + 10 = 124 cycles. CPI for this finite batch is 124 / 100 = 1.24. If the clock runs at 2 GHz, a cycle is 0.5 ns and the total is 62 ns.

A predictor that reduces mispredictions from five to two saves six cycles, assuming the clock and other penalties stay constant. The improved total is 118 cycles, or 59 ns. If the new predictor also changed the clock period, calculate time again with the new period because cycle count alone would not decide the comparison.

## Check yourself

How many cycles would the original five-stage design take for 20 instructions with three one-cycle stalls and no branch penalties? The answer is 20 + 4 + 3 = 27. The three stall cycles add to the 24-cycle ideal batch.
