# Skill Card: Static and Kinetic Dry Friction (`dry_friction`)

Status: approved (human-verified on 2026-11-29; added two-block stack worked numeric example in [c6])

## [c1] Definition and Scope Boundary
**Dry (Coulomb) friction** is the tangential contact force resisting relative sliding (or impending sliding) between two dry solid surfaces in contact.
- **In scope**: static friction inequality `0 <= f_s <= mu_s N`, impending motion `f_max = mu_s N`, kinetic friction `f_k = mu_k N`, friction angle `phi_s = atan(mu_s)` and angle of repose, blocks on horizontal and inclined planes, stacked blocks, and **slipping vs tipping** criteria for rigid bodies.
- **Out of scope**: wedge and screw friction (`wedge_screw_friction`), belt friction (`belt_friction`), disk/bearing friction (`disk_bearing_friction`), and rolling resistance (`rolling_resistance`).

## [c2] Coulomb Friction Laws
Let `N` be the normal contact force between the two surfaces, `mu_s` the coefficient of static friction, and `mu_k` the coefficient of kinetic friction (typically `mu_k < mu_s`):
- **No motion (equilibrium)**: static friction `f` is an **unknown reaction** determined solely from equilibrium equations, subject to:
  `0 <= f <= f_max = mu_s * N`.
  **Critical rule**: `f = mu_s * N` holds **ONLY** at the instant of impending slipping, NOT for arbitrary static equilibrium!
- **Impending slipping**: `f = f_max = mu_s * N`, opposing the direction of impending relative motion.
- **Sliding (kinetic)**: `f_k = mu_k * N`, opposing the direction of actual relative motion (independent of contact area and approximately independent of sliding speed).
- **Angle of static friction**: `phi_s = atan(mu_s)` is the angle between the normal force `N` and the total contact reaction `R = sqrt(N^2 + f_max^2)` at impending slip.
- **Angle of repose**: a block resting freely on a rough incline of angle `theta` begins to slide down when `W sin(theta) = mu_s W cos(theta)`, i.e. `tan(theta) = mu_s` -> `theta_slip = atan(mu_s) = phi_s` (independent of mass!).

## [c3] Canonical Solution Procedure (Equilibrium vs Impending Motion)
1. Draw a complete FBD showing weight `W`, applied forces, normal reaction `N`, and friction `f` opposing the tendency to move.
2. **If motion state is unknown**: assume **static equilibrium** (do NOT set `f = mu_s N` yet!). Solve `sum F_x = 0` and `sum F_y = 0` for `N` and required `f`.
3. **Check the friction limit**: compute `f_max = mu_s * N`.
   - If `|f| <= f_max`: the body remains at **rest**, and the true friction force is the equilibrium value `f`.
   - If `|f| > f_max`: static equilibrium is impossible; the body **slips**, and the actual friction force drops to `f_k = mu_k * N`.

## [c4] Inclined Plane and Slipping vs Tipping
- **Push/pull at angle `alpha` on horizontal floor**:
  - Pulling upward at angle `alpha`: `N = W - P sin(alpha)` (reduces `N` and therefore reduces `f_max`!).
  - Pushing downward at angle `alpha`: `N = W + P sin(alpha)` (increases `N` and increases `f_max`!).
  - Optimal upward pull angle to minimize `P` for impending slip on a horizontal surface: `alpha = phi_s = atan(mu_s)`, giving `P_min = W sin(phi_s)`.
- **Block on an incline of angle `theta`** (no other vertical loads): `N = W cos(theta)`.
  - Minimum force `P` parallel up the incline to **prevent sliding down**: `P_min = W (sin(theta) - mu_s cos(theta))` (if `tan(theta) > mu_s`).
  - Minimum force `P` parallel up the incline to **start moving up**: `P_up = W (sin(theta) + mu_s cos(theta))`.
- **Slipping vs tipping** for a uniform rectangular block of width `b`, height `H`, weight `W`, pushed horizontally by force `P` at height `h` above the base:
  - Force to cause **impending slip**: `P_slip = mu_s * W`.
  - Force to cause **impending tip** about the leading bottom corner (where `N` shifts to the corner, `x = b/2` from center): `sum M_corner = 0` -> `P_tip * h = W * (b / 2)` -> `P_tip = W * b / (2h)`.
  - **Whichever force is smaller happens first**: if `P_slip < P_tip` (equivalently `mu_s < b / (2h)`), the block **slips**; if `P_tip < P_slip` (`mu_s > b / (2h)`), the block **tips**.

## [c5] Worked Example
A uniform crate (`W = 200 N`, width `b = 0.8 m`, height `H = 1.2 m`) rests on a rough floor (`mu_s = 0.40`, `mu_k = 0.30`).
- **Case 1**: A horizontal push `P = 50 N` is applied at height `h = 0.6 m`:
  - `N = 200 N`, `f_max = 0.40 * 200 = 80 N`.
  - Required friction `f = 50 N <= 80 N`, and `P_tip = 200 * 0.8 / (2 * 0.6) = 133.3 N > 50 N`.
  - The crate stays at rest with `f = 50 N` (NOT `80 N`!).
- **Case 2**: Increase `P` until motion begins at `h = 1.1 m`:
  - `P_slip = 0.40 * 200 = 80 N`.
  - `P_tip = 200 * 0.8 / (2 * 1.1) = 72.73 N`.
  - Since `P_tip = 72.73 N < P_slip = 80 N`, the crate **tips** first at `P = 72.73 N`.

## [c6] Stacked Blocks and Multi-Contact Systems
When block A rests on block B on a rough floor, there are **two** friction interfaces: `f_1` between A and B, and `f_2` between B and the floor. Each interface has its own normal force (`N_1 = W_A`, `N_2 = W_A + W_B`) and its own limit (`mu_{s1} N_1`, `mu_{s2} N_2`). Never assume both surfaces reach impending slip simultaneously — test each possible slip mode (A slips on B while B stays still; A and B move together while B slips on floor) and take the smallest required force.
- **Worked stack example**: Block A (`W_A = 100 N`) rests on top of Block B (`W_B = 200 N`) on a horizontal floor. Given `mu_{s,AB} = 0.30` and `mu_{s,floor} = 0.20`:
  - `N_1 = 100 N` -> max friction between A and B is `f_{1,max} = 0.30 * 100 = 30 N`.
  - `N_2 = 100 + 200 = 300 N` -> max friction at floor is `f_{2,max} = 0.20 * 300 = 60 N`.
  - If horizontal pull `P` acts on top block A: Mode 1 (A slips on B) requires `P = f_{1,max} = 30 N` (at which floor friction is only `30 N <= 60 N`, so B does not move). Mode 2 (A and B move together) would require `P = 60 N`, which exceeds the `30 N` that surface AB can transmit. Thus motion starts at `P = 30 N` with A sliding on stationary B.

## [c7] Common Student Misconceptions
1. **Always setting `f = mu_s * N` in static equilibrium**: if the applied load is below `mu_s N`, actual friction equals the applied load, not `mu_s N`.
2. **Assuming `N = W` on an incline or with an angled force**: on an incline `N = W cos(theta)`; with an angled force `P`, `N = W +- P sin(alpha)`.
3. **Using `mu_s` once sliding has started**: kinetic friction is `f_k = mu_k * N`.
4. **Assuming friction increases with contact area**: Coulomb dry friction depends on `N` and `mu`, not apparent area.
5. **Forgetting to check tipping when a push is applied above the base**: tall narrow blocks or high push points can tip before `P` reaches `mu_s W`.
6. **Pointing friction in the wrong direction on an incline**: friction opposes **impending** motion (up the incline if preventing downward slip; down the incline if pushing the block up).

## [c8] Quick Reference Table
| Regime / Formula | Expression | Condition |
| --- | --- | --- |
| Static equilibrium | `0 <= f <= mu_s N` | Solve from equilibrium first |
| Impending slip | `f_max = mu_s N` | Threshold of motion |
| Kinetic sliding | `f_k = mu_k N` | Active relative sliding |
| Angle of repose | `phi_s = atan(mu_s)` | Independent of mass |
| Slip vs tip (horizontal push at `h`) | `P_slip = mu_s W`, `P_tip = W b / (2h)` | Smaller `P` governs |
