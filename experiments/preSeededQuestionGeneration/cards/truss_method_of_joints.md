# Skill Card: 2D Trusses — Method of Joints (`truss_method_of_joints`)

Status: approved (human-verified on 2026-11-29; cleaned up [c5] worked example wording and added cascading zero-force example in [c6])

## [c1] Definition and Scope Boundary
A **2D simple truss** is a planar pin-jointed framework of straight, slender, weightless bars connected at frictionless pins, with all external loads and support reactions applied **strictly at the joints**. Under these assumptions, every bar is a **two-force member** carrying purely axial **tension (T)** or **compression (C)**.
- **In scope**: ideal truss assumptions, static determinacy (`m + r = 2j`), support reactions for the whole truss, free-body diagrams (FBD) of individual pin joints (`sum Fx = 0`, `sum Fy = 0`), identifying tension vs compression, and zero-force member inspection rules.
- **Out of scope**: method of sections (`truss_method_of_sections`), frames and machines with multi-force members (`beams_frames_loading`), and 3D space trusses.

## [c2] Equilibrium Equations and Determinacy
- Each pin joint in 2D is a **concurrent force system** (all member lines of action pass through the pin), so moment equilibrium is automatically satisfied and each joint provides **two** independent scalar equations:
  `sum F_x = 0`, `sum F_y = 0`.
- For a truss with `j` joints, `m` members, and `r` independent support reaction components (typically `r = 3` for a pin + roller):
  - `m + r = 2j`: necessary condition for **static determinacy** (sufficient if the truss is geometrically stable / non-collapsible).
  - `m + r < 2j`: statically **unstable** (mechanism).
  - `m + r > 2j`: statically **indeterminate** (degree of indeterminacy = `(m + r) - 2j`).
- **Sign convention at a joint**: draw unknown member forces **pulling away from the joint** (assuming **tension**). A positive solved value confirms **tension (T)**; a negative solved value indicates **compression (C)** (pushing toward the joint).

## [c3] Method of Joints Procedure
1. **Whole-truss equilibrium** (when needed): draw the external FBD of the entire truss and solve `sum F_x = 0`, `sum F_y = 0`, `sum M_O = 0` for the support reactions. (Sometimes you can start directly at a loaded free joint with at most 2 unknowns.)
2. **Spot zero-force members** using the inspection rules in `[c4]` to simplify the truss before computing.
3. **Choose a joint with at most 2 unknown member forces** (and at least 1 known force).
4. **Draw the joint FBD** with member forces drawn in tension (away from the pin), resolve inclined members into `F cos(theta)` and `F sin(theta)`, and solve `sum F_x = 0` and `sum F_y = 0`.
5. **Transfer known forces** to adjacent joints (Newton's third law: if member AB pulls away from joint A in tension, it also pulls away from joint B in tension) and repeat.

## [c4] Zero-Force Member Rules and Edge Cases
- **Rule 1 (two non-collinear members)**: if **exactly two** non-collinear members meet at a joint that has **no external load and no support reaction**, then **both** members are zero-force members (`F1 = F2 = 0`).
- **Rule 2 (three members, two collinear)**: if **three** members meet at an unloaded joint (no external load or reaction) and **two of them are collinear**, then the **third (non-collinear) member** is a zero-force member (`F3 = 0`), and the two collinear members carry equal axial force (`F1 = F2`).
- **Important caveat**: Rule 1 and Rule 2 do **NOT** hold if an external load or a non-zero support reaction acts at that joint — UNLESS the external load itself is collinear with the two collinear members (in which case the third non-collinear member is still zero!).
- **Role of zero-force members**: even though they carry zero load under a specific loading case, they are kept in real trusses to maintain stability, prevent buckling of long compression chords, and carry force under alternative load cases.

## [c5] Worked Example
Consider a right-triangular truss ABC: pin support at A `(0, 0)`, roller support at B `(4 m, 0)` with vertical reaction upward, and top joint C `(0, 3 m)`. A horizontal external load of `12 kN` pointing to the right (`+x`) acts at joint C `(0, 3 m)`.
- Member AC is vertical (length 3 m); member AB is horizontal (length 4 m); member BC is inclined with `dx = 4 m, dy = 3 m, L = 5 m` (`cos theta = 4/5 = 0.8`, `sin theta = 3/5 = 0.6`).
- **Joint C** has only 2 unknowns (`F_AC` downward along `-y`, `F_BC` along `(+0.8, -0.6)`):
  - `sum F_x = 0`: `12 + 0.8 F_BC = 0` -> `F_BC = -15 kN` (**15 kN Compression**).
  - `sum F_y = 0`: `-F_AC - 0.6 F_BC = 0` -> `F_AC = -0.6(-15) = +9 kN` (**9 kN Tension**).
- **Joint B** (roller gives vertical reaction `R_By` upward):
  - `sum F_x = 0`: `-F_AB - 0.8 F_BC = 0` -> `F_AB = -0.8(-15) = +12 kN` (**12 kN Tension**).
  - `sum F_y = 0`: `R_By + 0.6 F_BC = 0` -> `R_By = -0.6(-15) = +9 kN` upward.

## [c6] Cascading Zero-Force Elimination and Geometry Traps
- Removing a zero-force member identified by Rule 1 or Rule 2 can turn an adjacent 4-member joint into a 3-member joint with two collinear bars, triggering a **cascade** of additional zero-force members.
  - **Cascade example**: in a Pratt roof/bridge truss where bottom chord joints `D` and `E` are unloaded and top chord joint `F` directly above `D` is also unloaded: at `D`, two collinear bottom-chord bars meet one vertical bar `DF` -> by Rule 2, `F_DF = 0`. Once `DF` is zero (effectively removed), joint `F` now has two collinear top-chord bars and one diagonal `FE` with no external load -> by Rule 2 again, `F_FE = 0`! Always re-inspect adjacent joints after eliminating each zero-force bar.
- A truss can satisfy `m + r = 2j` and still be **geometrically unstable** (e.g., all reactions concurrent or parallel, or a rectangular panel with no diagonal brace while another panel is over-braced).

## [c7] Common Student Misconceptions
1. **Reversing tension/compression arrow directions**: drawing compression pointing away from the joint instead of toward it.
2. **Forgetting to flip the arrow direction when moving to the opposite end of a member**: a tension bar pulls away from BOTH of its end joints (opposite spatial directions).
3. **Applying the zero-force rule at a joint that has an external load or support reaction**: an external force breaks the unloaded-joint assumption unless it is collinear with the two collinear bars.
4. **Swapping `sin(theta)` and `cos(theta)`** when resolving inclined members relative to horizontal vs vertical angles.
5. **Thinking `m + r = 2j` guarantees stability**: it is necessary for determinacy, not sufficient for geometric stability.
6. **Starting at a joint with 3 unknowns** without first finding support reactions or zero-force members.

## [c8] Quick Reference Table
| Quantity / Check | Formula / Rule | Meaning |
| --- | --- | --- |
| Joint equilibrium (2D) | `sum F_x = 0`, `sum F_y = 0` | 2 equations per joint |
| Determinacy check | `m + r = 2j` | Statically determinate (if stable) |
| Tension (T) | Arrow pulls **away** from joint | Positive under tension convention |
| Compression (C) | Arrow pushes **toward** joint | Negative under tension convention |
| Zero-force Rule 1 | 2 non-collinear bars, unloaded joint | Both = `0` |
| Zero-force Rule 2 | 3 bars (2 collinear), unloaded joint | Non-collinear bar = `0` |
