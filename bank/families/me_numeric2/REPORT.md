# Mechanical engineering numeric family, second set (`me_numeric2`)

144 deterministic items for seed 0: 96 numeric, 48 multiple choice.
Output: `bank/out/me_numeric2.jsonl`, written by `python -m bank.families.me_numeric2.generate`.

## Skills (16), 9 items each

| Skill | easy | medium | hard |
|---|---|---|---|
| pid_controller_introduction | 3 | 3 | 3 |
| steam_velocity_triangles | 3 | 3 | 3 |
| euler_turbomachine_equation | 3 | 3 | 3 |
| centrifugal_pump_head_power | 3 | 3 | 3 |
| sdof_forced_transfer_function | 3 | 3 | 3 |
| forced_harmonic_response | 3 | 3 | 3 |
| free_vibration_damping | 3 | 3 | 3 |
| state_space_model_representation | 3 | 3 | 3 |
| carnot_cycle_efficiency | 3 | 3 | 3 |
| first_law_closed_energy_balance | 3 | 3 | 3 |
| first_law_control_volume | 3 | 3 | 3 |
| saturation_phase_change | 3 | 3 | 3 |
| finite_difference_formulae | 3 | 3 | 3 |
| plane_stress_plane_strain | 3 | 3 | 3 |
| sn_curve_endurance_limit | 3 | 3 | 3 |
| similitude_geometric_kinematic_dynamic | 3 | 3 | 3 |

Each skill has 3 items per band. Variant 1 is multiple choice, variants 0 and 2 are numeric.

## Difficulty

Parts by level: easy (1, 1, 2), medium (2, 2, 3), hard (3, 3, 4). Calculation is 1 + level + (1 if mcq), capped at 4.

## Keys and checks

- PID: closed form vs trapezoid (constant error) or Simpson (linear error).
- Steam triangles: work from whirl velocities vs exit-whirl recomputation; diagram efficiency as work over jet kinetic energy.
- Euler head and centrifugal power: head from the Euler equation vs power over flow and head; hydraulic and shaft power from rho g Q H.
- SDOF and forced response: closed-form magnitude vs complex modulus; phase by atan2 vs atan with quadrant correction.
- Free vibration: damped frequency two ways; logarithmic decrement from peak ratio; amplitude after n cycles from the recursion.
- State space: companion matrix entries vs characteristic polynomial constant term.
- Carnot: temperature-ratio form vs reciprocal identity between efficiency and heat-pump COP.
- First law closed: Q minus W vs m cv times the temperature rise; control volume: steady-flow energy and continuity.
- Saturation: lever rule for quality, volume and enthalpy, with the inverse relation as the check.
- Finite differences: quadratic test functions, so forward and backward errors are exact (a h) and the central second difference is exact (2a).
- Plane stress: Mohr radius vs roots of the characteristic quadratic.
- Endurance: product of Marin factors vs exponential of log-sum; Basquin life vs logarithm check.
- Similitude: Froude and Reynolds scaling vs an alternate ratio chain.
- Irrational results are rounded to 3 decimal places in both methods before comparing.

## Left out

- No fatigue beyond Basquin's law and the Marin factors given in the stem.
- No mixed-mode or transient steam state beyond saturation.
- No sign-convention ambiguity in phase angles beyond the atan2 convention.

## Tests

`bank/families/me_numeric2/test_gen.py`: every item passes `check_item`; `check_spread` is empty; stems unique; no stem repeats a sentence; answer form stated once; 20 sampled items re-solved; rerun is byte-identical to `bank/out/me_numeric2.jsonl`; mcq reasons match the key.
