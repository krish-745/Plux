# Skill Card: Normal and Shear Stress (`normal_shear_stress`)

Status: approved (human-verified on 2026-11-29; added punch-shear formula and oblique-plane worked numerical example)

## [c1] Definition and Scope Boundary
**Stress** is the internal force intensity (force per unit area) acting across an imaginary cut plane inside a deformable body.
- **In scope**: average normal stress (`sigma = P / A`), average direct shear stress (`tau = V / A`), single shear vs double shear in bolted/pinned connections, bearing stress (`sigma_b = P / (t * d)`), allowable stress and factor of safety (`FS`), and normal/shear stress on an **oblique plane** of an axially loaded bar.
- **Out of scope**: strain and Hooke's law (`stress_strain_relation`), full 3D stress tensor (`cauchy_formula`), axial elongation `PL/AE` (`axially_loaded_members`), and torsion (`torsion_circular_shafts`).

## [c2] Core Formulas and Units
- **Average normal stress** on a cross-section of area `A` under a centric axial force `P` (passing through the centroid):
  `sigma = P / A` (positive for **tension**, negative for **compression**).
- **Average direct shear stress** on a shear plane of area `A_s` carrying shear force `V`:
  `tau_avg = V / A_s`.
- **Single shear** (e.g., lap joint with one shear plane): `V = P`, so `tau = P / A_pin`, where `A_pin = (pi / 4) d^2`.
- **Double shear** (e.g., clevis joint with two symmetric shear planes): each plane carries `V = P / 2`, so `tau = P / (2 A_pin) = 2P / (pi d^2)`.
- **Average bearing stress** between a cylindrical pin of diameter `d` and a plate of thickness `t`:
  `sigma_b = P / A_b = P / (t * d)` (projected rectangular area `t * d`, NOT half the cylindrical circumference!).
- **Punching shear stress**: punching a hole of perimeter `p` (for a circle of diameter `d`, `p = pi * d`) through a plate of thickness `t` shears across the cylindrical lateral area `A_shear = p * t = pi * d * t`, giving `tau_punch = P / (pi * d * t)`.
- **Factor of safety (FS)**:
  `FS = sigma_fail / sigma_allow = tau_fail / tau_allow >= 1`, where `sigma_allow = sigma_fail / FS`.
- **SI units**: `1 Pa = 1 N/m^2`; **`1 MPa = 10^6 Pa = 1 N/mm^2`**; `1 GPa = 10^3 MPa`. Using forces in **N** and areas in **mm^2** directly yields stress in **MPa**!

## [c3] Oblique Plane under Uniaxial Tension
For a prismatic bar of cross-sectional area `A` carrying axial tensile force `P` (so `sigma_0 = P / A`), consider an oblique cut whose normal makes angle `theta` with the bar axis (so the cut area is `A_theta = A / cos(theta)`):
- Normal force on the plane: `N = P cos(theta)`.
- Shear force on the plane: `V = P sin(theta)`.
- **Normal stress on the oblique plane**:
  `sigma_theta = N / A_theta = (P / A) cos^2(theta) = sigma_0 cos^2(theta)`.
- **Shear stress on the oblique plane**:
  `tau_theta = V / A_theta = (P / A) sin(theta) cos(theta) = (sigma_0 / 2) sin(2 * theta)`.

## [c4] Invariants, Extrema, and Design Edge Cases
- **Uniaxial extrema**:
  - Maximum normal stress occurs at `theta = 0 deg` (cross-section): `sigma_max = sigma_0`, `tau = 0`.
  - Maximum shear stress occurs at **`theta = 45 deg`**: `tau_max = sigma_0 / 2`, and on that same 45-degree plane, `sigma_45 = sigma_0 / 2` (NOT zero!).
- **Net area at a bolt hole**: when computing tensile normal stress in a plate of width `w`, thickness `t`, with a centered bolt hole of diameter `d`, the minimum (net) cross-sectional area is `A_net = (w - d) * t`, NOT `w * t`.
- **Multi-bolt joints**: if `n` identical bolts share a centric load `P` equally in single shear, each bolt carries `P / n`; in double shear, each shear plane carries `P / (2n)`.
- **Governing design limit**: when a connection must satisfy multiple limits (pin shear, plate tension, plate bearing), the **maximum allowable load** is the **minimum** of the individual allowable loads, and the **minimum required dimension** is the **maximum** of the required dimensions.

## [c5] Worked Example
**Example A (Clevis joint)**: A steel clevis pin of diameter `d = 20 mm` connects a flat bar (`t = 12 mm`, `w = 50 mm`) under centric tension `P = 31.416 kN = 31416 N`:
1. **Pin area**: `A_pin = pi * (10 mm)^2 = 314.159 mm^2`.
2. **Double-shear stress in pin**: `tau = P / (2 A_pin) = 31416 / (2 * 314.159) = 50.0 MPa`.
3. **Bearing stress on bar**: `sigma_b = P / (t * d) = 31416 / (12 * 20) = 130.9 MPa`.
4. **Net tensile stress in bar at the hole**: `A_net = (50 - 20) * 12 = 360 mm^2`, so `sigma_net = 31416 / 360 = 87.3 MPa`.

**Example B (Oblique plane)**: A bar of cross-sectional area `A = 500 mm^2` carries an axial tensile load `P = 80 kN = 80000 N`, giving `sigma_0 = 80000 / 500 = 160 MPa`. On an oblique plane whose normal is at `theta = 30 deg` to the bar axis:
- `sigma_30 = 160 * cos^2(30 deg) = 160 * 0.75 = 120.0 MPa`.
- `tau_30 = (160 / 2) * sin(60 deg) = 80 * 0.8660 = 69.28 MPa`.
- Maximum shear stress on any plane is `tau_max = 160 / 2 = 80.0 MPa` at `theta = 45 deg`.

## [c6] Stepped Bars and Combined Section Cuts
For a stepped axial bar with multiple segments of different areas and intermediate point loads, cut each segment separately and find its **internal** axial force `P_i` via equilibrium before computing `sigma_i = P_i / A_i`. The largest stress does not necessarily occur in the segment with the largest internal force — a thinner segment with a smaller force can have higher `P_i / A_i`.

## [c7] Common Student Misconceptions
1. **Forgetting the factor of 2 in double shear**: using `tau = P / A` instead of `P / (2A)` on a clevis pin.
2. **Unit conversion errors between kN, mm^2, and MPa**: forgetting `1 kN = 1000 N` or `1 N/mm^2 = 1 MPa`.
3. **Using gross area `w * t` instead of net area `(w - d) * t`** at a bolt hole in tension.
4. **Using half-circumference `(pi/2) d * t` for bearing area** instead of projected area `d * t`.
5. **Forgetting `A_theta = A / cos(theta)` on an oblique plane**: writing `sigma_theta = sigma_0 cos(theta)` instead of `sigma_0 cos^2(theta)`.
6. **Assuming normal stress is zero on the 45-degree maximum-shear plane**: in uniaxial tension, `sigma_45 = sigma_0 / 2 = tau_max`.

## [c8] Quick Reference Table
| Stress type | Formula | Notes |
| --- | --- | --- |
| Average normal | `sigma = P / A` | Centric axial load |
| Single shear | `tau = P / A_pin` | 1 shear plane |
| Double shear | `tau = P / (2 A_pin)` | 2 shear planes |
| Bearing | `sigma_b = P / (t * d)` | Projected area `t * d` |
| Oblique normal / shear | `sigma_0 cos^2(theta)`, `(sigma_0/2) sin(2 theta)` | Max shear `sigma_0/2` at `45 deg` |
| Unit identity | `1 MPa = 1 N/mm^2` | `1 kN = 1000 N` |
