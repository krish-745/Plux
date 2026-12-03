# Skill Card: Area Moment of Inertia & Parallel-Axis Theorem (`area_moment_of_inertia`)

Status: approved (human-verified on 2026-11-29; added complete worked unsymmetric T-beam numerical calculation in [c6])

## [c1] Definition and Scope Boundary
The **area moment of inertia** (second moment of area) of a planar region `A` measures how its area is distributed relative to a reference axis, governing bending stiffness in beams and torsional stiffness in shafts.
- **In scope**: integral definitions (`I_x`, `I_y`, polar `J_O = I_x + I_y`), standard centroidal formulas (rectangle, triangle, circle, semicircle), the **parallel-axis theorem** (`I = I_bar + A d^2`), composite areas (addition of sub-shapes and subtraction of cutouts/holes), and **radius of gyration** (`k = sqrt(I / A)`).
- **Out of scope**: computing centroids from scratch (`centroids`, except where needed for composite `y_bar`), mass moment of inertia (dynamics), products of inertia `I_xy` / Mohr's circle of inertia, and beam bending stress `My/I`.

## [c2] Integral Definitions and Standard Centroidal Formulas
- **Definitions**:
  - `I_x = integral_A y^2 dA` (always `> 0`, units `m^4`, `cm^4`, or `mm^4`).
  - `I_y = integral_A x^2 dA`.
  - **Polar moment of inertia** about origin `O`: `J_O = integral_A r^2 dA = I_x + I_y` (perpendicular-axis theorem for planar areas).
  - **Radius of gyration**: `k_x = sqrt(I_x / A)`, `k_y = sqrt(I_y / A)`, `k_O = sqrt(J_O / A)` (units of length, e.g. `mm`).
- **Standard centroidal formulas** (axis passing through the shape's **centroid** `C`):
  - **Rectangle** (width `b`, height `h`): `I_bar_x = b h^3 / 12`, `I_bar_y = h b^3 / 12`. About its **base**: `I_base = b h^3 / 3`.
  - **Triangle** (base `b`, height `h`, centroid at `h/3` from base): `I_bar_x = b h^3 / 36` (parallel to base). About its **base**: `I_base = b h^3 / 12`.
  - **Circle** (radius `r`, diameter `d = 2r`): `I_bar_x = I_bar_y = (pi / 4) r^4 = (pi / 64) d^4`; `J_C = (pi / 2) r^4 = (pi / 32) d^4`.
  - **Semicircle** (radius `r`, flat diameter along x-axis): about the flat diameter, `I_x = I_y = (pi / 8) r^4`; centroid lies at `y_bar = 4r / (3 pi)` above the diameter, so about the centroidal x-axis `I_bar_x = (pi/8 - 8/(9 pi)) r^4 ≈ 0.1098 r^4`.

## [c3] The Parallel-Axis Theorem
If `I_bar` is the area moment of inertia about an axis passing through the **centroid** of the area, then the moment of inertia about any **parallel** axis at perpendicular distance `d` from the centroidal axis is:
`I = I_bar + A * d^2`
- **Polar form**: `J_O = J_C + A * d^2`, where `d` is the distance from centroid `C` to point `O`.
- **Radius of gyration form**: `k^2 = k_bar^2 + d^2`.
- **Minimum property**: because `A * d^2 >= 0`, the **centroidal axis** always has the **smallest** moment of inertia among all parallel axes (`I >= I_bar`).

## [c4] Critical Rules and Edge Cases
- **One axis MUST be centroidal**: you CANNOT jump directly from one non-centroidal axis `a` to another non-centroidal axis `b` using `I_b = I_a + A d_{ab}^2`! You must first step back to the centroid (`I_bar = I_a - A d_a^2`) and then step out to `b` (`I_b = I_bar + A d_b^2`).
- **Exponent sensitivity**: in `b h^3 / 12`, `h` is the dimension **perpendicular** to the reference axis and is **cubed**, while `b` is parallel to the axis and is linear. Doubling the height multiplies `I_x` by **8**; doubling the width multiplies `I_x` by **2**.
- **Composite areas with cutouts/holes**:
  `I_total = sum(I_bar_i + A_i * d_i^2)` where holes/cutouts enter with **negative** `I_bar_i` and **negative** `A_i`.
  For the centroidal `I_bar_total` of a composite shape, first find the composite centroid `Y_bar = sum(A_i y_i) / sum(A_i)`, then set `d_i = |y_i - Y_bar|` for every sub-shape and hole!
- **Radius of gyration is NOT additive**: `k_total != k_1 + k_2`, and `k_total != sqrt(k_1^2 + k_2^2)` when areas differ; always compute `I_total` and `A_total` first, then `k_total = sqrt(I_total / A_total)`.

## [c5] Worked Example
Find `I_x` about the bottom edge of a rectangle of width `b = 60 mm` and height `h = 100 mm`, and find its radius of gyration `k_x` about the bottom edge:
1. Area: `A = 60 * 100 = 6000 mm^2`.
2. Centroidal moment of inertia: `I_bar_x = 60 * 100^3 / 12 = 5,000,000 mm^4`.
3. Distance from centroid to bottom edge: `d = h / 2 = 50 mm`.
4. Parallel-axis theorem: `I_base = 5,000,000 + 6000 * 50^2 = 5,000,000 + 15,000,000 = 20,000,000 mm^4` (matches `b h^3 / 3 = 60 * 10^6 / 3`).
5. Radius of gyration about base: `k_base = sqrt(20,000,000 / 6000) = sqrt(3333.33) = 57.74 mm`.

## [c6] Hollow Sections and T-Beams (Composite Example)
For a **symmetric hollow rectangle** (outer `B x H`, concentric cutout `b x h`): both share the same centroid (`d = 0`), so:
`I_bar_x = (B H^3 - b h^3) / 12`.
For a **hollow circular tube** (outer radius `R`, inner radius `r`):
`I_bar_x = (pi / 4)(R^4 - r^4)` (NOT `(pi / 4)(R - r)^4`!).
For an **unsymmetric T-section** (flange on top of web): the composite centroid `Y_bar` does NOT lie at the centroid of either rectangle, so BOTH the flange and the web require non-zero `A_i (y_i - Y_bar)^2` terms:
- **Worked T-beam example**: vertical web is `20 mm` wide by `80 mm` tall (`y` from `0` to `80 mm`: `A_1 = 1600 mm^2`, `y_1 = 40 mm`, `I_{bar,1} = 20 * 80^3 / 12 = 853,333.33 mm^4`); top horizontal flange is `80 mm` wide by `20 mm` thick (`y` from `80` to `100 mm`: `A_2 = 1600 mm^2`, `y_2 = 90 mm`, `I_{bar,2} = 80 * 20^3 / 12 = 53,333.33 mm^4`).
  1. Composite centroid from bottom (`y = 0`): `Y_bar = (1600 * 40 + 1600 * 90) / (1600 + 1600) = 65.0 mm`.
  2. Shifts: `d_1 = |40 - 65| = 25 mm`, `d_2 = |90 - 65| = 25 mm`.
  3. Composite `I_bar_x = (853,333.33 + 1600 * 25^2) + (53,333.33 + 1600 * 25^2) = 1,853,333.33 + 1,053,333.33 = 2,906,666.67 mm^4`.

## [c7] Common Student Misconceptions
1. **Applying the parallel-axis theorem between two non-centroidal axes directly** (`I_b = I_a + A d_{ab}^2`).
2. **Cubing the wrong dimension**: using `h b^3 / 12` instead of `b h^3 / 12` for `I_x`.
3. **Writing `(pi / 4)(R - r)^4` for a hollow circle** instead of `(pi / 4)(R^4 - r^4)`.
4. **Using `b h^3 / 12` for a triangle's centroidal axis** instead of `b h^3 / 36` (`b h^3 / 12` is about the triangle's base!).
5. **Forgetting to subtract BOTH `I_bar_hole` AND `A_hole * d_hole^2`** when removing an off-center hole.
6. **Using `y_i` from the bottom edge as `d_i` instead of `|y_i - Y_bar|`** when computing the composite centroidal moment of inertia.

## [c8] Quick Reference Table
| Shape | Area `A` | Centroidal `I_bar_x` | Base / Diameter `I_x` | Polar `J_C` |
| --- | --- | --- | --- | --- |
| Rectangle (`b x h`) | `b h` | `b h^3 / 12` | `b h^3 / 3` | `b h (b^2 + h^2) / 12` |
| Triangle (`b x h`) | `b h / 2` | `b h^3 / 36` | `b h^3 / 12` | — |
| Circle (radius `r`) | `pi r^2` | `(pi / 4) r^4` | `(pi / 4) r^4` | `(pi / 2) r^4` |
| Semicircle (radius `r`) | `(pi / 2) r^2` | `~0.1098 r^4` | `(pi / 8) r^4` | — |
| Parallel-axis theorem | — | `I = I_bar + A d^2` | `k^2 = k_bar^2 + d^2` | `J_O = J_C + A d^2` |
