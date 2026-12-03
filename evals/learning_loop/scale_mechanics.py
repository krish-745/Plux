"""Seeded, code-keyed mechanics candidates for six thin prerequisite pools."""

from __future__ import annotations

from hashlib import sha256
from math import cos, pi, radians, sin, sqrt, tan

SKILLS = (
    "area_moment_of_inertia",
    "dry_friction",
    "centroids",
    "system_of_particles_momentum",
    "potential_equilibrium",
    "torsion_circular_shafts",
)
FORMS = ("direct_model", "composition_or_limit", "parameter_sensitivity", "diagnose_misconception")
SOURCE_IDS = {
    "area_moment_of_inertia": (
        "n_mex13_56357c_99911e9e",
        "n_mex13_962678_7500d55b",
        "n_mex19_99ffde_5dd6ac03",
        "n_mex19_f29d7b_6cebbda2",
    ),
    "dry_friction": (
        "n_mex04_694e15_0d176f59",
        "n_mex04_694e15_0e09a5a5",
        "n_mex04_694e15_3776f53a",
        "n_mex04_694e15_444748dc",
    ),
    "centroids": (
        "n_mex04_153d27_00d8950b",
        "n_mex04_153d27_132d2608",
        "n_mex04_153d27_21fca2a5",
        "n_mex04_153d27_35926e1c",
    ),
    "system_of_particles_momentum": ("n_phx01_d22f0c_53a8ca81", "n_phx01_d22f0c_9fa88fa5"),
    "potential_equilibrium": ("n_phx01_81c621_62c95e0f", "n_phx01_81c621_693029b7", "n_phx01_d77e3e_f511f90a"),
    "torsion_circular_shafts": (
        "n_mex19_923455_65dae825",
        "n_mex19_923455_b2605a20",
        "n_mex19_a0f7b9_db318862",
        "n_mex23_73143f_3173d3a4",
    ),
}


def _params(seed: int, skill: str, slot: int) -> tuple[int, int, int]:
    digest = sha256(f"scale-mechanics-v2:{seed}:{skill}:{slot}".encode()).digest()
    # Bounded, slot-distinct bases make every case auditable and prevent stem collisions.
    # The first input gives each slot a distinct physical scale; seed hashes vary the cases.
    return 1 + 2 * slot + digest[0] % 2, 1 + digest[1] % 4 + slot, 1 + digest[2] % 4 + slot


def _problem(skill: str, form: str, a: int, b: int, c: int):
    """Return stem, keyed option, derivation, and three conceptually wrong options."""
    if skill == "area_moment_of_inertia":
        width, height, d = a, b, c
        i_centroid = width * height**3 / 12
        if form == "direct_model":
            key = f"{i_centroid:.3f} cm^4"
            stem = f"A rectangle is {width} cm wide and {height} cm high. Find its second moment of area about its centroidal horizontal axis."
            reason = f"For a rectangle about its centroidal horizontal axis, I=bh³/12={width}({height})³/12={i_centroid:.3f} cm⁴."
            wrong = [
                (f"{width * height**3 / 3:.3f} cm^4", "The value bh³/3 is about a base edge, not the centroidal axis."),
                (
                    f"{2 * i_centroid:.3f} cm^4",
                    "This doubles the requested centroidal moment without a second region or shift.",
                ),
                (f"{width * height:.3f} cm^4", "Area has units cm² and is not a second moment of area."),
            ]
        elif form == "composition_or_limit":
            shifted = i_centroid + width * height * d**2
            key = f"{shifted:.3f} cm^4"
            stem = f"The rectangle ({width} cm × {height} cm) has centroidal I={i_centroid:.3f} cm⁴. Find I about a parallel axis {d} cm away."
            reason = (
                f"Parallel-axis theorem gives I=I_c+Ad²={i_centroid:.3f}+({width * height})({d})²={shifted:.3f} cm⁴."
            )
            wrong = [
                (
                    f"{i_centroid:.3f} cm^4",
                    "This leaves the axis at the centroid and omits the parallel-axis increment.",
                ),
                (
                    f"{i_centroid + width * height * (d + 1) ** 2:.3f} cm^4",
                    "This overstates the offset by one centimetre before squaring it.",
                ),
                (
                    f"{width * height**3 / 3 + width * height * d**2:.3f} cm^4",
                    "The component I must be centroidal before adding Ad².",
                ),
            ]
        elif form == "parameter_sensitivity":
            key = "4 times as large"
            stem = f"For a {width}×{height} cm rectangle, the parallel-axis increment is Ad². If offset changes from {d} cm to {2 * d} cm, how does that increment change?"
            reason = f"The increment scales with d², so A(2d)²/(Ad²)=4; the increment becomes four times as large."
            wrong = [
                ("2 times as large", "This scales linearly with d and misses the square."),
                ("unchanged", "The axis offset directly changes the parallel-axis term."),
                ("8 times as large", "This incorrectly cubes the distance."),
            ]
        else:
            key = f"{i_centroid + width * height * d**2:.3f} cm^4"
            stem = f"A learner shifts a {width} cm × {height} cm rectangle's centroidal horizontal axis by {d} cm and writes I=bh³/12+Ad. What is the corrected I?"
            reason = f"Replace Ad by Ad²: I={i_centroid:.3f}+{width * height}({d})²={key}."
            wrong = [
                (
                    f"{i_centroid + width * height * (d + 1) ** 2:.3f} cm^4",
                    "This squares a distance one centimetre larger than the stated offset.",
                ),
                (f"{i_centroid:.3f} cm^4", "This omits the shift entirely."),
                (
                    f"{width * height**3 / 3 + width * height * d**2:.3f} cm^4",
                    "This uses the edge-axis component value in place of the centroidal value.",
                ),
            ]
    elif skill == "dry_friction":
        mass, theta = a + 2, 5 + 3 * c
        mu = round(max(0.35 + b / 20, tan(radians(theta)) + 0.25), 2)
        n_force = mass * 10 * cos(radians(theta))
        demand = mass * 10 * sin(radians(theta))
        limit = mu * n_force
        if form == "direct_model":
            key = f"{demand:.2f} N; rest is feasible"
            stem = f"A {mass} kg block is at rest on a {theta}° incline with μ_s={mu:.2f}; use g=10 m/s². Find the friction needed for equilibrium and state whether static friction can supply it."
            reason = f"Equilibrium requires f=mg sinθ={demand:.2f} N. The available limit μ_sN={limit:.2f} N exceeds demand, so rest is feasible."
            wrong = [
                (
                    f"{limit:.2f} N; rest is feasible",
                    "The limiting value μ_sN is a capacity, not the actual friction when demand is smaller.",
                ),
                (
                    f"{mass * 10:.2f} N; rest is feasible",
                    "Friction balances the component parallel to the plane, not the full weight.",
                ),
                (
                    f"{demand:.2f} N; rest is impossible",
                    "Because demand is below μ_sN, static equilibrium is possible.",
                ),
            ]
        elif form == "composition_or_limit":
            key = f"{limit:.2f} N"
            stem = f"A {mass} kg block is on a {theta}° incline with μ_s={mu:.2f}; use g=10 m/s². What is the maximum static-friction force available before slip?"
            reason = f"N=mg cosθ={n_force:.2f} N, so f_s,max=μ_sN={limit:.2f} N."
            wrong = [
                (f"{demand:.2f} N", "This is the force needed for equilibrium here, not the maximum capacity."),
                (f"{mu * mass * 10:.2f} N", "This uses mg as the normal force and ignores the incline angle."),
                (
                    f"{mass * 10 * cos(radians(theta)):.2f} N",
                    "This is the normal force; multiply by μ_s to get the friction limit.",
                ),
            ]
        elif form == "parameter_sensitivity":
            mu_min = tan(radians(theta))
            key = f"{mu_min:.3f}"
            stem = f"For a {mass} kg block on a {theta}° incline, what minimum static coefficient μ_s is needed to prevent sliding?"
            reason = f"At the threshold mg sinθ=μ_smg cosθ; cancelling mg gives μ_s,min=tanθ={mu_min:.3f}."
            wrong = [
                (f"{sin(radians(theta)):.3f}", "This omits the normal-force cosine in the threshold ratio."),
                (
                    f"{cos(radians(theta)):.3f}",
                    "The threshold is a ratio of parallel to normal components, not the normal component alone.",
                ),
                (f"{1 / mu_min:.3f}", "This inverts tanθ and swaps the parallel and normal components."),
            ]
        else:
            key = f"{demand:.2f} N; no slip"
            stem = f"A learner says a resting {mass} kg block on a {theta}° incline with μ_s={mu:.2f} always experiences friction μ_smg. Using g=10 m/s², give the actual equilibrium friction and whether the block can remain at rest."
            reason = f"Static friction adjusts to demand: mg sinθ={demand:.2f} N. Since μ_sN={limit:.2f} N is larger, the block remains at rest."
            wrong = [
                (
                    f"{limit:.2f} N; no slip",
                    "This confuses the maximum static friction with the actual force required.",
                ),
                (f"{demand:.2f} N; slides", "The demand is below the static limit, so it does not slide."),
                (f"{mass * 10:.2f} N; no slip", "This balances the full weight instead of its downslope component."),
            ]
    elif skill == "centroids":
        w1, h1, w2, h2 = a, b, c, a + 1
        area1, area2 = w1 * h1, w2 * h2
        ybar = (area1 * h1 / 2 + area2 * h2 / 2) / (area1 + area2)
        if form == "direct_model":
            key = f"{ybar:.3f} cm"
            stem = f"Two side-by-side rectangles share a bottom baseline: {w1}×{h1} cm and {w2}×{h2} cm. Find their composite centroid ȳ above the baseline."
            reason = f"Area-weight the component centroids: ({area1}·{h1 / 2:g}+{area2}·{h2 / 2:g})/({area1}+{area2})={ybar:.3f} cm."
            wrong = [
                (f"{(h1 / 2 + h2 / 2) / 2:.3f} cm", "This averages component centroids without weighting by area."),
                (f"{(h1 + h2) / 2:.3f} cm", "This uses each rectangle's top edge rather than its centroid."),
                (
                    f"{(area1 * h1 / 2 + area2 * h2 / 2):.3f} cm",
                    "This is the first area moment; divide by total area to obtain a centroid.",
                ),
            ]
        elif form == "composition_or_limit":
            # L section: horizontal flange and vertical web overlap in a square counted once.
            t = min(a, b, c)
            flange_width = a + t
            flange, web, overlap = flange_width * t, b * t, t * t
            y_f, y_w, y_o = t / 2, b / 2, t / 2
            keyval = (flange * y_f + web * y_w - overlap * y_o) / (flange + web - overlap)
            key = f"{keyval:.3f} cm"
            stem = f"An L-section is the union of a {flange_width}×{t} cm bottom flange and a {t}×{b} cm vertical web, with their {t}×{t} cm corner overlap counted once. Find ȳ above the bottom."
            reason = f"Subtract the overlap in area weighting: ({flange}·{y_f}+{web}·{y_w}−{overlap}·{y_o})/({flange}+{web}−{overlap})={keyval:.3f} cm."
            wrong = [
                (f"{(flange * y_f + web * y_w) / (flange + web):.3f} cm", "This double-counts the common corner area."),
                (
                    f"{(y_f + y_w) / 2:.3f} cm",
                    "This gives equal weight to unequal component areas and counts the overlap.",
                ),
                (f"{y_w:.3f} cm", "This uses only the web centroid and ignores the flange area."),
            ]
        elif form == "parameter_sensitivity":
            # Add an extra top rectangle and measure centroid movement.
            extra_area = w2 * h1
            before = h1 / 2
            after = (area1 * before + extra_area * (h1 + h1 / 2)) / (area1 + extra_area)
            key = f"{after - before:.3f} cm upward"
            stem = f"A {w1}×{h1} cm rectangle has centroid at h/2. Add a {w2}×{h1} cm plate directly on top. By how far does the combined centroid move upward?"
            reason = f"The added plate centroid is at {h1 + h1 / 2:g} cm; area weighting moves ȳ from {before:g} to {after:.3f} cm, a shift of {after - before:.3f} cm."
            wrong = [
                (f"{h1 / 2:.3f} cm upward", "This reports the original centroid location, not its change."),
                (
                    f"{h1:.3f} cm upward",
                    "The movement is less than the full plate height because the original area remains.",
                ),
                (f"0.000 cm upward", "Adding area above the old centroid necessarily raises the composite centroid."),
            ]
        else:
            key = f"{ybar:.3f} cm"
            stem = f"A learner averages the two rectangle centroid heights for a {w1}×{h1} cm and {w2}×{h2} cm pair. What is the correct composite ȳ above their common baseline?"
            reason = f"Use areas as weights, not equal weights: ({area1}·{h1 / 2:g}+{area2}·{h2 / 2:g})/({area1}+{area2})={ybar:.3f} cm."
            wrong = [
                (
                    f"{(h1 / 2 + h2 / 2) / 2:.3f} cm",
                    "This is the unweighted average of component-centroid coordinates.",
                ),
                (f"{(h1 + h2) / 2:.3f} cm", "This averages top edges rather than centroids."),
                (f"{h2 / 2:.3f} cm", "This ignores the first rectangle and uses only the taller component."),
            ]
    elif skill == "system_of_particles_momentum":
        m1, m2, v1, v2 = a, b, c, -(c + 1)
        p1, p2 = m1 * v1, m2 * v2
        if form == "direct_model":
            keyval = p1 + p2
            key = f"{keyval} kg·m/s"
            stem = f"Particles of {m1} kg and {m2} kg have x-velocities +{v1} and {v2} m/s. Find the system's total x-momentum."
            reason = f"Add signed momenta: pₓ={m1}(+{v1})+{m2}({v2})={keyval} kg·m/s."
            wrong = [
                (f"{abs(p1) + abs(p2)} kg·m/s", "This adds momentum magnitudes and loses the negative direction."),
                (f"{(m1 + m2) * v1} kg·m/s", "This incorrectly assigns the first particle's velocity to both masses."),
                (f"{p1} kg·m/s", "This omits the second particle's momentum."),
            ]
        elif form == "composition_or_limit":
            keyval = (p1 + p2) / (m1 + m2)
            key = f"{keyval:.3f} m/s"
            stem = f"A {m1} kg particle moves at +{v1} m/s and a {m2} kg particle at {v2} m/s. Find their centre-of-mass velocity along x."
            reason = f"v_cm=P/M=({p1}+{p2})/({m1}+{m2})={keyval:.3f} m/s."
            wrong = [
                (f"{(v1 + v2) / 2:.3f} m/s", "This averages velocities equally instead of weighting by mass."),
                (f"{v1 + v2:.3f} m/s", "The velocity sum is not the centre-of-mass velocity."),
                (f"{(p1 - p2) / (m1 + m2):.3f} m/s", "This flips the sign of the already negative second momentum."),
            ]
        elif form == "parameter_sensitivity":
            final = (p1 + p2) / (m1 + m2)
            key = f"{final:.3f} m/s"
            stem = f"A {m1} kg particle at +{v1} m/s and a {m2} kg particle at {v2} m/s stick together in an isolated collision. What is their common velocity immediately after collision?"
            reason = f"Conserve momentum: (m1v1+m2v2)/(m1+m2)=({p1}+{p2})/({m1 + m2})={final:.3f} m/s."
            wrong = [
                (f"{v1 + v2:.3f} m/s", "Velocities do not add in a collision; total momentum is conserved."),
                (f"{(v1 + v2) / 2:.3f} m/s", "This gives equal weight to particles with different masses."),
                (
                    f"{(abs(p1) + abs(p2)) / (m1 + m2):.3f} m/s",
                    "This discards the direction of the second particle's momentum.",
                ),
            ]
        else:
            key = f"{p1 + p2} kg·m/s"
            stem = f"A learner treats both particles' momenta as positive magnitudes. For masses {m1}, {m2} kg and velocities +{v1}, {v2} m/s, what is the correct total x-momentum?"
            reason = f"Momentum is signed: {p1}+({p2})={p1 + p2} kg·m/s; the second velocity points in −x."
            wrong = [
                (f"{abs(p1) + abs(p2)} kg·m/s", "This adds magnitudes and ignores the second particle's direction."),
                (f"{(m1 + m2) * v1} kg·m/s", "This incorrectly assigns the first particle's velocity to both masses."),
                (f"{p1} kg·m/s", "This omits the second particle's momentum."),
            ]
    elif skill == "potential_equilibrium":
        alpha = a + 1  # U=x^4/4-alpha*x^2/2; U'=x(x²-alpha)
        root = sqrt(alpha)
        stable = f"x=±{root:.3f}: stable minima"
        if form == "direct_model":
            key = stable
            stem = f"For U(x)=x⁴/4−{alpha}x²/2, which nonzero equilibria occur and are they stable or unstable?"
            reason = f"U′=x(x²−{alpha})=0 gives x=±√{alpha}=±{root:.3f}; U″=3x²−{alpha}=2{alpha}>0, so both are stable minima."
            wrong = [
                (f"x=0: stable; x=±{root:.3f}: unstable", "At zero U″=−α<0; at the nonzero roots U″=2α>0."),
                (f"x=0: unstable only", "This omits the two nonzero stationary points."),
                (f"x=±{alpha:.3f}: stable minima", "The root solves x²=α, so it is √α rather than α."),
            ]
        elif form == "composition_or_limit":
            key = "x=0: unstable maximum"
            stem = f"For U(x)=x⁴/4−{alpha}x²/2, classify the equilibrium at x=0 using the local curvature."
            reason = f"U′(0)=0 and U″(0)=−{alpha}<0, so x=0 is a local maximum and an unstable equilibrium."
            wrong = [
                ("x=0: stable minimum", "Negative curvature means the potential decreases away from x=0."),
                (f"x=±{root:.3f}: unstable maxima", "Those nonzero stationary points have positive curvature."),
                ("x=0 is not an equilibrium", "U′(0)=0, so the point is stationary."),
            ]
        elif form == "parameter_sensitivity":
            root2 = sqrt(2 * alpha)
            key = f"{root2 / root:.3f} times farther from zero"
            stem = f"In U=x⁴/4−αx²/2, the stable wells are at ±√α. If α doubles from {alpha} to {2 * alpha}, how does each well's distance from zero change?"
            reason = f"The well location scales as √α; the ratio is √(2α)/√α=√2={root2 / root:.3f}."
            wrong = [
                ("2.000 times farther from zero", "The location depends on the square root of α, not linearly on α."),
                ("unchanged", "Changing α moves the roots of U′=x(x²−α)."),
                ("0.500 times as far from zero", "Doubling α increases, rather than halves, the root magnitude."),
            ]
        else:
            key = stable
            stem = f"A learner uses U′′=0 to locate equilibria of U(x)=x⁴/4−{alpha}x²/2. Give the actual nonzero equilibria and their stability."
            reason = f"Equilibria solve U′=x(x²−{alpha})=0, giving x=±{root:.3f}; U″ at either is 2{alpha}>0, hence stable minima."
            wrong = [
                (f"x=±{root:.3f}: unstable maxima", "The roots are right, but positive U″ identifies minima."),
                (
                    f"x=±{sqrt(alpha / 3):.3f}: stable minima",
                    "These solve U″=0, which locates curvature changes rather than equilibria.",
                ),
                ("x=0: stable minimum", "At zero U″=−α<0, so it is a maximum."),
            ]
    else:  # torsion_circular_shafts
        torque, length, diameter = 2 * a, b, c + 2
        polar = pi * diameter**4 / 32
        # T in N m and L in m, with G in N/mm² and dimensions in mm: both ×1000.
        twist = torque * 1000 * length * 1000 / (80000 * polar)
        tau = torque * 1000 * (diameter / 2) / polar
        if form == "direct_model":
            key = f"{twist:.6f} rad"
            stem = f"A solid shaft (G=80,000 N/mm²) has d={diameter} mm, L={length} m, and T={torque} N·m. Find the angle of twist in radians."
            reason = f"J=πd⁴/32={polar:.3f} mm⁴. Convert T={torque * 1000} N·mm and L={length * 1000} mm; θ=TL/GJ={twist:.6f} rad."
            wrong = [
                (f"{twist / 1000:.6f} rad", "This converts torque to N·mm but leaves length in metres."),
                (f"{twist * 1000:.6f} rad", "This applies one extra factor of 1000 after converting both values."),
                (
                    f"{torque * length / (80000 * polar):.6f} rad",
                    "This leaves both SI inputs unconverted while using millimetre material/geometric units.",
                ),
            ]
        elif form == "composition_or_limit":
            key = f"{tau:.3f} N/mm²"
            stem = f"For a solid circular shaft with T={torque} N·m and d={diameter} mm, find the maximum torsional shear stress."
            reason = f"τ_max=Tc/J, with T={torque * 1000} N·mm, c={diameter / 2:g} mm, and J={polar:.3f} mm⁴, gives {tau:.3f} N/mm²."
            wrong = [
                (f"{(torque * 1000 / polar):.3f} N/mm²", "This omits the outer radius c in τ=Tc/J."),
                (
                    f"{(torque * 1000 * (diameter / 2) / (2 * polar)):.3f} N/mm²",
                    "This uses J=πd⁴/16, twice the correct polar moment for a solid circle.",
                ),
                (
                    f"{(torque * (diameter / 2) / polar):.3f} N/mm²",
                    "This leaves torque in N·m while geometry is in millimetres.",
                ),
            ]
        elif form == "parameter_sensitivity":
            key = "1/16 as large"
            stem = f"For a solid shaft with T={torque} N·m and L={length} m, diameter changes from {diameter} mm to {2 * diameter} mm. What fraction of the original twist remains?"
            reason = "For a solid circle J∝d⁴ and θ=TL/(GJ), so doubling d divides twist by 2⁴=16."
            wrong = [
                (
                    "1/2 as large",
                    "This treats twist as inversely proportional to diameter rather than its fourth power.",
                ),
                ("1/4 as large", "The polar moment scales with d⁴, not d²."),
                ("16 times as large", "A larger diameter raises J and therefore reduces twist."),
            ]
        else:
            key = f"{twist:.6f} rad"
            stem = f"A learner converts T={torque} N·m but leaves L={length} m unchanged while using G=80,000 N/mm² and d={diameter} mm. What is the correctly converted twist?"
            reason = f"Both conversions are required: T={torque * 1000} N·mm and L={length * 1000} mm. Then θ=TL/GJ={twist:.6f} rad."
            wrong = [
                (
                    f"{twist / 1000:.6f} rad",
                    "This converts torque but fails to convert length from metres to millimetres.",
                ),
                (f"{twist * 1000:.6f} rad", "This applies an extra ×1000 after converting both values."),
                (
                    f"{twist * 1000000:.6f} rad",
                    "This applies the ×1000 conversion twice to one input and again to the product.",
                ),
            ]

    options = [(key, reason, True)] + [(label, explanation, False) for label, explanation in wrong]
    # Do not repair collisions with arbitrary values: a collision means the case is invalid.
    labels = [entry[0] for entry in options]
    if len(set(labels)) != 4:
        raise ValueError(f"colliding options for {skill}/{form}: {labels}")
    return stem, key, reason, options


def _case_params(seed: int, skill: str, slot: int) -> tuple[int, int, int]:
    form = FORMS[slot // 3]
    a, b, c = _params(seed, skill, slot)
    last_error = None
    for retry in range(100):
        try:
            _problem(skill, form, a, b, c)
            return a, b, c
        except ValueError as error:
            last_error = error
            if "colliding options" not in str(error):
                raise
            # Resample deterministic physical inputs; never synthesize a filler distractor.
            b, c = b + 2, c + 3
    else:
        raise ValueError(f"could not form four distinct conceptual options for {skill}/{form}: {last_error}")


def _item(seed: int, skill: str, slot: int) -> dict:
    form = FORMS[slot // 3]
    a, b, c = _case_params(seed, skill, slot)
    stem, key, solution, choices = _problem(skill, form, a, b, c)
    options = [choice[0] for choice in choices]
    for i in range(3, 0, -1):
        j = sha256(f"{seed}:{skill}:{slot}:shuffle:{i}".encode()).digest()[0] % (i + 1)
        options[i], options[j] = options[j], options[i]
    explanations = {label: why for label, why, _ in choices}
    solution += " Option analysis: " + " ".join(
        f"{chr(65 + i)} ({label}): {explanations[label]}" for i, label in enumerate(options)
    )
    return {
        "id": f"g_scale_mechanics_{skill}_s{seed}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[options.index(key)],
        "solution": solution,
        "reasoning_form": form,
        "tests": [{"skill": skill, "w": 1.0}],
        "provenance": {
            "kind": "original",
            "reference": "PRD v2 DSY-07/QB-01/QB-02; source skill anchors: "
            + ",".join(SOURCE_IDS[skill])
            + "; original recombination",
            "quote": False,
        },
        "needs_figure": False,
    }


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Generate 12 deterministic MCQs per skill; keys and independent checks are code-derived."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return {skill: [_item(seed, skill, slot) for slot in range(12)] for skill in SKILLS}


def generate_by_graph(seed: int = 0) -> dict[str, list[dict]]:
    return {"common": [item for rows in generate(seed).values() for item in rows]}
