# ME numeric family (`me_numeric`)

126 deterministic items for seed 0: 63 numeric, 63 multiple choice (keys A: 15, B: 16, C: 16, D: 16).
Output: `bank/out/me_numeric.jsonl`, written by `python -m bank.families.me_numeric.generate`.

## Skills (14), 9 primary items each

Each skill has 3 levels (easy, medium, hard) by 3 variants, alternating numeric and multiple choice via `(skill_index + level + variant) % 2`. Two hard cross-skill items also carry a secondary skill tag (`conduction_fourier_law_1d` at weight 0.4 on the combined conduction-convection wall item; `rectilinear_motion_kinematics` at weight 0.4 on the incline slide-speed item).

| Skill | Easy | Medium | Hard | Total tagged | Numeric / MCQ | Formulas & problems covered |
| --- | --- | --- | --- | --- | --- | --- |
| `flexure_composite_pure_bending` | 3 | 3 | 3 | 9 | 5 / 4 | $\sigma = M y / I$ for solid rectangles, symmetric I-sections, and two-layer composite beams via transformed sections |
| `conduction_fourier_law_1d` | 3 | 3 | 4 | 10 | 4 / 6 | $q = k A \Delta T / L$, 3-layer series walls (heat rate & interface temperature), contact resistance $\Delta T_c$, series-parallel walls, and combined wall-convection |
| `rankine_cycle_efficiency` | 3 | 3 | 3 | 9 | 5 / 4 | Ideal Rankine efficiency from given enthalpies, pump work $v_1 \Delta P$, reheat Rankine, and regenerative Rankine with one open feedwater heater |
| `brayton_cycle_efficiency` | 3 | 3 | 3 | 9 | 4 / 5 | $\eta = 1 - r_p^{(1-\gamma)/\gamma}$, work ratio $w_{\text{net}}/w_t$ from $(T_1, T_3, r_p)$, and non-ideal Brayton with $\eta_c, \eta_t$ |
| `bernoulli_streamline_energy` | 3 | 3 | 3 | 9 | 5 / 4 | Horizontal/inclined pipe reducers, Torricelli tank outlet, horizontal Venturi flow rate, Venturi with U-tube mercury manometer, and pressurized tank nozzle |
| `convection_newton_cooling` | 3 | 3 | 3 | 9 | 4 / 5 | $q = h A (T_s - T_\infty)$, lumped-capacitance sphere cooling time & total heat transfer ($Bi < 0.1$), and combined conduction-convection surface temperature |
| `euler_forward_method` | 3 | 3 | 3 | 9 | 5 / 4 | 2-step linear, 3-step non-autonomous linear, 4-step nonlinear ($y^2$), and 3-step Euler discretization error against exact $e^{-at}$ |
| `newton_viscosity` | 3 | 3 | 3 | 9 | 4 / 5 | Parallel-plate linear shear drag, parabolic channel profile $\tau = \mu\,du/dy$, unequal-clearance double-sided plate, and concentric journal bearing torque/power |
| `particle_newton_second_law` | 3 | 3 | 3 | 9 | 5 / 4 | Block pulled up rough incline, pulley-connected block + hanging mass tension/acceleration, horizontal push on rough incline, and incline speed after distance $s$ |
| `rectilinear_motion_kinematics` | 3 | 3 | 4 | 10 | 5 / 5 | Constant-acceleration displacement and stopping distance, linear $a(t)$ polynomial, quadratic $a(t)$ BVP, and total distance with velocity reversals |
| `sdof_equation_of_motion` | 3 | 3 | 3 | 9 | 5 / 4 | Undamped $\omega_n$ and $f_n$, damping ratio $\zeta$, damped frequency $\omega_d$, damped period $T_d$, and logarithmic decrement $\delta$ from $m, c, k$ |
| `strain_energy_bending` | 3 | 3 | 3 | 9 | 4 / 5 | $U = \int M^2/(2EI)\,dx$ for cantilever (end load, couple, UDL, combined UDL+load) and simply supported beams (central and eccentric point loads) |
| `integral_momentum_equation` | 3 | 3 | 3 | 9 | 5 / 4 | Water jet on normal flat plate, stationary curved vane ($F_x$ and resultant $F$), pressurized $90^\circ$ reducing bend, and moving curved vane |
| `hertz_contact_stress` | 3 | 3 | 3 | 9 | 4 / 5 | Peak Hertz contact pressure $p_0$ for identical spheres, dissimilar parallel cylinders, sphere on flat plate, and roller in concave seat (formula constants stated in stems) |

## Bands and difficulty

Difficulty parts follow the generator rubric:
- `concepts`, `length`, `insight`: easy `(1, 1, 2)`, medium `(2, 2, 3)`, hard `(3, 3, 4)`.
- `calculation`: `min(4, 1 + level + (1 if format == "mcq" else 0))`.

Raw score distribution across the 126 items:
- Easy (`5`: 21, `6`: 21) -> 42 items
- Medium (`9`: 21, `10`: 21) -> 42 items
- Hard (`13`: 21, `14`: 21) -> 42 items

## Keys and independent cross-checks

Every item is computed by a primary method and cross-checked against an independent second method; any seed salt whose two methods disagree is rejected:
- Flexure: $Mc/I$ vs section modulus / parallel-axis theorem / transforming the opposite material.
- Conduction: thermal resistance network vs $2\times 2$ interface-temperature linear solver / Biot weighting.
- Rankine: $(w_t - w_p)/q_{\text{in}}$ vs $1 - q_{\text{out}}/q_{\text{in}}$.
- Brayton: closed-form pressure-ratio formula vs cycle-temperature ratio / $1 - q_{\text{out}}/q_{\text{in}}$.
- Bernoulli: pressure form vs total-head form / area-inverse-squares / energy conservation.
- Convection: $L_c = D/6$ vs $V/A_s$; total $\rho V c \Delta T$ vs time-integrated heat rate.
- Euler: iterative loop vs closed-form 2-step expression or recursive evaluator.
- Viscosity: $\tau A$ vs $P_{\text{visc}}/U$; analytic derivative vs exact central difference; shear-force arm vs Petroff's equation.
- Particle dynamics: FBD equations vs work-energy over unit displacement / $2\times 2$ elimination.
- Kinematics: SUVAT vs average velocity; analytic antiderivative vs Simpson / 3-point Gauss-Legendre quadrature.
- SDOF: $\omega_n, c_c, T_d, \delta$ vs static-deflection identity and characteristic polynomial roots.
- Strain energy: closed-form piecewise integrals vs 3-point Gauss-Legendre quadrature.
- Integral momentum: component balance vs half-angle vector identity / impulse thrust norm.
- Hertz contact: direct peak-pressure $p_0$ formulas vs contact patch radius $a$ (or half-width $b$) and $p_0 = \frac{3F}{2\pi a^2}$ (or $\frac{2F'}{\pi b}$).

## Multiple choice and numeric formatting

- All 63 MCQ items have 4 distinct options (distinct values and strings), balanced keys (15-16 per letter), and 3 genuine named mistakes in `distractor_reasons` (no generic near-miss fallbacks).
- All 63 numeric items state SI units and exact rounding in the stem (`tolerance = 0.0` for exact integers, `0.5 * 10^(-dp)` for rounded values).

## Left out

- No asymmetric/unsymmetric bending with biaxial moments or shear stress in beams.
- No transient 1D conduction with $Bi \ge 0.1$ (Heisler charts / series solutions).
- No viscous losses / Darcy-Weisbach friction factor in Bernoulli items.
- No radiation heat transfer or variable specific heats in Brayton cycles.
- No tangential friction or subsurface von Mises / Tresca shear stress in Hertz contact.

## Tests

`bank/families/me_numeric/test_gen.py` verifies `check_item`, `check_spread`, per-skill band counts, solution line counts (2-5), byte-identical determinism against `bank/out/me_numeric.jsonl`, independent stem-parsed re-solving of 20 items across all 14 skills, MCQ option/reason/key balance, and numeric rounding/unit statements.
