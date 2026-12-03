"""Deterministic numeric checks for shared mechanics and mathematics skills."""
from fractions import Fraction

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_noncs_c01"
SKILLS = (
    "normal_shear_stress", "area_moment_of_inertia", "stress_strain_relation",
    "separable_linear_first_order", "torsion_circular_shafts", "centroids",
    "dry_friction", "generalised_coordinates_phase_space",
)
PI = Fraction(31416, 10000)


def _integrate_polar_moment(radius):
    # Simpson's rule is exact for the cubic moment density of a thin circular shell.
    midpoint_density = 2*PI*(radius/2)**3
    outer_density = 2*PI*radius**3
    return radius*(4*midpoint_density + outer_density)/6


def _build(skill, level, alternate):
    n = level + 2
    if skill == "normal_shear_stress":
        if alternate:
            force, area = 120*n, 6*n
            answer = Fraction(force, area)
            stem = f"A plate carries a uniform normal force of {force} N over {area} mm^2. Find the normal stress in N/mm^2."
            work = f"Normal stress is force divided by area: {force}/{area} = {answer} N/mm^2."
            # Reconstruct the integer stress from the force balance.
            check = next(stress for stress in range(force + 1) if stress*area == force)
        else:
            force, width, height = 90*n, 3*n, 2*n
            area = width*height
            answer = Fraction(3*force, 2*area)
            stem = (f"A rectangular beam section is {width} mm wide and {height} mm high under a transverse shear force "
                    f"of {force} N. Using the maximum-shear formula for a rectangle, find maximum shear stress in N/mm^2.")
            work = f"For a rectangle, τmax=3V/(2A)=3({force})/(2({area}))={answer} N/mm^2."
            # Independently evaluate VQ/(It), where Q=wh²/8 and I=wh³/12.
            first_moment = Fraction(width*height**2, 8)
            inertia = Fraction(width*height**3, 12)
            check = Fraction(force)*first_moment/(inertia*width)
    elif skill == "area_moment_of_inertia":
        width, height, offset = 2*n, 3*n, n
        if alternate:
            centroidal = Fraction(width*height**3, 12)
            answer = centroidal + width*height*offset**2
            stem = (f"A rectangle is {width} mm wide and {height} mm high. Find its second area moment about the horizontal axis "
                    f"parallel to its centroidal horizontal axis and {offset} mm above the centroid, in mm^4.")
            work = f"I about the centroid is bh^3/12={centroidal} mm^4. Shift by Ad^2=({width*height})({offset})^2; total={answer} mm^4."
            check = Fraction(width, 3) * (Fraction(height, 2)+offset)**3 - Fraction(width, 3) * (-Fraction(height, 2)+offset)**3
        else:
            answer = Fraction(width*height**3, 12)
            stem = f"Find the centroidal second area moment about the horizontal axis of a rectangle {width} mm wide and {height} mm high. Give the result in mm^4."
            work = f"For this axis I=bh^3/12={width}({height})^3/12={answer} mm^4."
            check = Fraction(width, 3) * (Fraction(height, 2)**3 - (-Fraction(height, 2))**3)
    elif skill == "stress_strain_relation":
        modulus_mpa = 400000
        if alternate:
            strain = Fraction(n, 1000)
            stress_mpa = modulus_mpa*strain
            answer = stress_mpa
            stem = f"A linear elastic material has Young's modulus {modulus_mpa} MPa and axial strain {float(strain):.3f}. Find tensile stress in MPa."
            work = f"Hooke's law gives σ=Eε={modulus_mpa}({strain})={stress_mpa} MPa."
            check = sum(Fraction(modulus_mpa, 1000) for _ in range(n))
        else:
            stress_mpa = 800*n
            answer = Fraction(stress_mpa, modulus_mpa)
            stem = f"A bar has axial stress {stress_mpa} MPa and Young's modulus {modulus_mpa} MPa. Find its dimensionless axial strain."
            work = f"From ε=σ/E, strain={stress_mpa}/{modulus_mpa}={answer}."
            thousandths = next(k for k in range(1, 1000) if modulus_mpa*k == stress_mpa*1000)
            check = Fraction(thousandths, 1000)
    elif skill == "separable_linear_first_order":
        if alternate:
            rate, equilibrium = n, n+1
            source = rate*equilibrium
            answer = Fraction(equilibrium)
            stem = f"For dimensionless time t, solve y' + {rate}y = {source} with y(0)={equilibrium}. Find y(1)."
            work = f"The equilibrium is source/rate={source}/{rate}={equilibrium}. Starting at equilibrium gives constant y, so y(1)={answer}."
            check = answer
            for _ in range(4):
                check += (source - rate*check)/4
        else:
            coefficient, endpoint, initial = n, 2, 1
            # Dimensionless x and y; y'=coefficient*x.
            answer = Fraction(initial) + Fraction(coefficient*endpoint**2, 2)
            stem = f"For dimensionless x, dy/dx={coefficient}x and y(0)=1. Find y(2)."
            work = f"Integrate: y(2)=1+∫₀² {coefficient}x dx=1+{coefficient}(2²)/2={answer}."
            check = Fraction(initial) + sum(Fraction(coefficient*(2*i+1), 2) for i in range(endpoint))
    elif skill == "torsion_circular_shafts":
        radius, torque, length, shear_modulus = Fraction(1, 50), 50*n, 1, 80_000_000_000
        # Use the declared pi convention to keep exact, reproducible arithmetic.
        polar_moment = PI*radius**4/2
        if alternate:
            answer = Fraction(torque*length, shear_modulus)/polar_moment
            stem = (f"A solid circular steel shaft has radius {float(radius):.4f} m, length {length} m, torque {torque} N m, "
                    f"and shear modulus {shear_modulus} Pa. Use π=3.1416 and J=πr^4/2. Find the twist in radians.")
            work = f"J=πr^4/2={polar_moment} m^4. Divide TL={torque*length} N m² by JG={polar_moment*shear_modulus} N m² to find the twist."
            check = torque*length/(_integrate_polar_moment(radius)*shear_modulus)
        else:
            answer = Fraction(2*torque, 1)/(PI*radius**3)
            stem = (f"A solid circular shaft has radius {float(radius):.4f} m and carries torque {torque} N m. "
                    "Using π=3.1416, find its maximum surface shear stress in Pa.")
            work = f"For a solid shaft J=πr^4/2, so τmax=Tr/J=2T/(πr^3)={float(answer):.4f} Pa."
            check = torque*radius/_integrate_polar_moment(radius)
    elif skill == "centroids":
        area1, area2 = (n*n, 3*n) if alternate else (n, 2*n)
        x1, x2 = (-n, 2*n) if alternate else (0, 3*n)
        first_moment = area1*x1 + area2*x2
        answer = Fraction(first_moment, area1+area2)
        stem = f"Two non-overlapping areas of {area1} cm^2 and {area2} cm^2 have x-centroids at {x1} cm and {x2} cm. Find the composite x-centroid in cm."
        work = f"The first moment is {area1}({x1})+{area2}({x2})={first_moment} cm^3. Divide by total area {area1+area2}: x̄={answer} cm."
        check = Fraction(x1) + Fraction(area2, area1+area2)*(x2-x1)
    elif skill == "dry_friction":
        mass, gravity = 2*n, 10
        normal = mass*gravity
        if alternate:
            answer = Fraction(normal, 2)
            stem = f"A {mass} kg block slides on a horizontal surface with kinetic friction coefficient 0.5. Use g=10 m/s^2. Find kinetic friction force in N."
            work = f"Normal force N=mg={normal} N. Kinetic friction μkN=0.5({normal})={answer} N."
            check = sum(Fraction(gravity, 2) for _ in range(mass))
        else:
            answer = Fraction(normal, 2)
            stem = f"A {mass} kg block rests on a horizontal surface with static friction coefficient 0.5. Use g=10 m/s^2. Find maximum static friction force in N."
            work = f"At impending slip, fs,max=μsN and N=mg={normal} N, so fs,max=0.5({normal})={answer} N."
            check = max(force for force in range(normal + 1) if 2*force <= normal)
    else:
        mass, velocity, delta = n, n+1, Fraction(1, 10)
        if alternate:
            # Momentum is the centered finite difference of quadratic kinetic energy.
            answer = mass*velocity
            stem = f"For a one-dimensional system with T(v)=½mv², mass {mass} kg, and velocity {velocity} m/s, estimate momentum by [T(v+δ)−T(v−δ)]/(2δ) with δ=0.1 m/s. Give kg m/s."
            work = f"Substitution in the centered difference gives ½m((v+δ)^2−(v−δ)^2)/(2δ)=mv={answer} kg m/s."
            check = (Fraction(mass, 2)*(velocity+delta)**2 - Fraction(mass, 2)*(velocity-delta)**2)/(2*delta)
        else:
            radius, rate = n+2, n
            answer = radius*rate
            stem = f"A point moves on a circle of radius {radius} m with generalized coordinate q and rate q̇={rate} rad/s. Find its tangent speed in m/s."
            work = f"Arc length is r q, so the tangent speed is r q̇={radius}({rate})={answer} m/s."
            start_angle = Fraction(1, 3)
            end_angle = start_angle + rate*delta
            check = (radius*end_angle - radius*start_angle)/delta

    hints = {
        "normal_shear_stress": ("Choose the stress relation that matches the stated loading and section.", "For the rectangular beam, evaluate VQ/(It); for uniform normal loading, divide axial force by area."),
        "area_moment_of_inertia": ("Identify the axis orientation before choosing the area-moment formula.", "For a shifted horizontal axis use the parallel-axis theorem; otherwise integrate y² over the rectangle."),
        "stress_strain_relation": ("Keep stress and modulus in the same unit before applying Hooke's law.", "Use σ=Eε, or rearrange to ε=σ/E; both stress values here are in MPa."),
        "separable_linear_first_order": ("Check whether the initial value is at equilibrium before solving the ODE.", "For y'=kx integrate from 0 to the endpoint; for the linear equation compare y(0) with b/a."),
        "torsion_circular_shafts": ("Use the solid circular polar moment and keep all length units consistent.", "Substitute J=πr⁴/2 into θ=TL/(JG) or τ=Tr/J, then round as requested."),
        "centroids": ("Use area as the weight for each x-coordinate.", "Add the first moments Aᵢxᵢ, then divide by the sum of the areas."),
        "dry_friction": ("First find the normal force; distinguish impending slip from sliding.", "On a horizontal surface N=mg; multiply by μs for the maximum static force or μk while sliding."),
        "generalised_coordinates_phase_space": ("Relate the generalized velocity to kinetic energy or Cartesian speed.", "For quadratic kinetic energy, differentiate with respect to velocity; the centered finite difference gives the same momentum."),
    }
    nudge, step = hints[skill]
    return Case(stem, work, answer, check, f"{skill}: independent formula evaluation", nudge, step)


BUILDERS = {skill: (lambda target: lambda _rng, level: _build(target, level, False))(skill) for skill in SKILLS}
ALTERNATES = {skill: (lambda target: lambda _rng, level: _build(target, level, True))(skill) for skill in SKILLS}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
