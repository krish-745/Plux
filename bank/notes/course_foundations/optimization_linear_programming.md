---
id: note_course_optimization_linear_programming
title: Linear programmes, corner points and dual bounds
graph: cs
course_code: CSX10
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: lp_formulation, w: 0.25}
  - {skill: lp_graphical_method, w: 0.25}
  - {skill: lp_standard_form, w: 0.15}
  - {skill: primal_dual, w: 0.35}
sources:
  - title: Linear programming, canonical and standard forms
    url: https://en.wikipedia.org/wiki/Linear_programming
    licence: CC BY-SA 4.0
  - title: Dual linear program, weak and strong duality
    url: https://en.wikipedia.org/wiki/Dual_linear_program
    licence: CC BY-SA 4.0
---

Start a linear programme by deciding what each variable measures. Write the objective in one unit, usually money or time. Write each constraint separately so that both sides have the same unit. A constraint can describe a limit on supplies, a minimum service level or a relationship between decisions. State any sign restrictions. An integer requirement changes the mathematical problem even if every equation remains linear.

## Read the feasible region

Each linear inequality restricts a two-variable problem to a half-plane. The feasible region is the intersection of those half-planes. Test a point to establish which side of each line to shade. A bounded region with at least one feasible point has a maximising vertex for a linear objective. Edges can contain several maximisers when the objective is constant along an optimal edge. An unbounded feasible region can still have a finite optimum. Whether the objective can grow without limit depends on its direction.

For an inequality of the form $a^T x \leq b$, introduce a nonnegative slack $s=b-a^Tx$ to write $a^Tx+s=b$. This equality holds at every feasible point in the reformulated problem. The original inequality is tight only when $s=0$. An original equality has no slack and must hold exactly.

## Worked example

A workshop makes batches $x$ and $y$. Its profit is $3x+2y$. Supply imposes $x+y\leq4$ and a separate capacity gives $x\leq2$. Treat both variables as nonnegative and divisible. The vertices are $(0,0), (2,0), (2,2), (0,4)$. The objective values are $0, 6, 10, 8$, so $(2,2)$ earns 10.

You can certify the answer without listing every vertex. Multiply the first constraint by 2 and the second by 1 and add. The result is $3x+2y\leq10$. The feasible plan $(2,2)$ reaches that bound. Those multipliers are a feasible solution of the dual. In maximisation form with nonnegative primal variables and upper-bound constraints, a collection of nonnegative multipliers is dual-feasible when its combined coefficients are at least the objective coefficients. The combined right-hand side is then an upper bound. Equality at a feasible plan proves optimality.

A bound is especially helpful when someone proposes a plausible alternative. It provides a short check independent of a table of candidate solutions.

## Check yourself

If the workshop can make at most three batches of $x$, use the same multipliers to get an upper bound of 11. The plan $(3,1)$ is feasible and attains it. If $x+y\leq1$ instead and the cap on $x$ is still 2, the old multipliers give a loose bound. Show a sharper upper bound using $3(x+y)$.

Further reading [linear programming and standard form](https://en.wikipedia.org/wiki/Linear_programming) and [dual linear programmes](https://en.wikipedia.org/wiki/Dual_linear_program).
