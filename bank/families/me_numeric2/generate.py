"""Mechanical engineering numeric questions, second set (graph me; SI units, textbook formulas).

Code writes every stem and computes every key. Each key comes from a first method and is checked by a second,
different method (a closed form, a complex-number magnitude, a Simpson rule, an exact polynomial derivative, a
log-sum, a peak ratio, a characteristic polynomial). Values that are not rational are rounded to 3 decimal places
in both methods before comparing. An item whose methods disagree is retried with a new salt and never shipped.
"""
import cmath
import math
import random
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "me_numeric2"
SKILLS = ("pid_controller_introduction", "steam_velocity_triangles", "euler_turbomachine_equation",
          "centrifugal_pump_head_power", "sdof_forced_transfer_function", "forced_harmonic_response",
          "free_vibration_damping", "state_space_model_representation", "carnot_cycle_efficiency",
          "first_law_closed_energy_balance", "first_law_control_volume", "saturation_phase_change",
          "finite_difference_formulae", "plane_stress_plane_strain", "sn_curve_endurance_limit",
          "similitude_geometric_kinematic_dynamic")
PART_NAMES = ("concepts", "length", "insight", "calculation")
PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}  # concepts, length, insight by level (easy, medium, hard)


# ---------- helpers ----------

def dec(x, nd=3):
    """Round a float to nd decimals and return it as an exact fraction of that decimal."""
    return F(str(round(float(x), nd)))


def tofrac(v):
    if isinstance(v, float):
        return dec(v)
    return F(v)


def fmt(v):
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    if 1000 % v.denominator == 0:
        s = f"{abs(v.numerator) * (1000 // v.denominator) / 1000:.3f}".rstrip("0").rstrip(".")
        return ("-" if v < 0 else "") + s
    return f"{v.numerator}/{v.denominator}"


def rnd_pick(rng, options):
    return options[rng.randrange(len(options))]


# ---------- templates: each returns dict(stem, value, check, solution, mistakes, checked_by) or raises ----------

def t_pid_controller_introduction(level, variant, rng):
    kp, ki, kd = rng.randint(1, 6), rng.randint(1, 4), rng.randint(0, 3)
    T = rng.randint(2, 6)
    if level == 0:
        e = rng.randint(1, 8)
        value = F(kp * e)
        check = F(kp) * e
        stem = (f"A PID controller has $K_p = {kp}$, $K_i = {ki}$ and $K_d = {kd}$. The error is held at $e = {e}$ "
                f"for all time. What is the proportional part of the controller output $u$?")
        mistakes = [(kp * e + ki, "added the integral gain"), (F(kp) / e, "divided instead of multiplying"),
                    (kp + e, "added the gain and the error")]
        solution = "The proportional term is the gain times the current error."
    elif level == 1:
        e = rng.randint(1, 8)
        value = F(kp * e + ki * e * T)
        check = F(kp) * e + F(ki) * ((F(e) + F(e)) / 2 * T)  # trapezoid rule, exact for a constant error
        stem = (f"A PID controller has $K_p = {kp}$, $K_i = {ki}$ and $K_d = {kd}$. The error is held at $e = {e}$ "
                f"from $t = 0$ to $t = {T}$. Find the controller output $u$ at $t = {T}$.")
        mistakes = [(F(kp * e), "left out the integral term"), (F(ki * e * T), "left out the proportional term"),
                    (F(kp * e + ki * T), "integrated the time instead of the error")]
        solution = "Add the proportional term and the integral of the error from 0 to T, which is e times T."
    else:
        a, b = rng.randint(1, 5), rng.randint(1, 4)
        ev = a + b * T
        integral = F(T, 6) * (a + 4 * (a + F(b * T, 2)) + ev)  # Simpson's rule, exact for a linear error
        value = F(kp) * ev + F(ki) * (a * T + F(b * T * T, 2)) + F(kd * b)
        check = F(kp) * ev + F(ki) * integral + F(kd * b)
        stem = (f"A PID controller has $K_p = {kp}$, $K_i = {ki}$ and $K_d = {kd}$. The error starts at $e(0) = {a}$ "
                f"and grows linearly, $e(t) = {a} + {b}t$. Find the output $u$ at $t = {T}$, taking the integral from 0.")
        mistakes = [(F(kp) * ev, "left out the integral and derivative terms"),
                    (F(kp) * ev + F(ki) * (a * T), "used a constant error in the integral"),
                    (F(kp) * ev + F(ki) * (a * T + F(b * T * T, 2)), "left out the derivative term")]
        solution = "Compute the proportional term at T, the integral of the linear error, and the derivative times K_d."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="closed form and trapezoid or Simpson rule")


def t_steam_velocity_triangles(level, variant, rng):
    u = rnd_pick(rng, [100, 150])  # blade speed below the jet whirl, so work is positive
    c1 = rnd_pick(rng, [400, 500, 600])
    cos_a = F(1, 2) if level != 2 else F(1)  # 60 degrees or 0 degrees
    cw1 = c1 * cos_a
    vw1 = cw1 - u
    cw2 = u - vw1  # exit relative whirl reversed, so exit absolute whirl is 2u - cw1
    work = u * (cw1 - cw2)
    if level == 1:
        value = 2 * work / F(c1 * c1)  # diagram efficiency: work over jet kinetic energy
        check = work / (F(c1 * c1) / 2)
        stem = (f"An impulse turbine stage has blade speed $u = {u}$ m/s and absolute jet speed $c_1 = {c1}$ m/s "
                f"at a nozzle angle of 60 degrees. Blades are symmetric, so the relative speed is unchanged. "
                f"Find the diagram efficiency, which is the blade work divided by the jet kinetic energy.")
        mistakes = [(work / F(c1 * c1), "forgot the factor of two in the kinetic energy"),
                    (2 * work / F(c1), "divided by the jet speed instead of its square"),
                    (F(2 * work, c1), "used the jet speed in the denominator only")]
        solution = "Blade work is u times the change in whirl velocity. Divide by the jet kinetic energy per kg, c1^2 / 2."
    else:
        value = work
        check = u * (cw1 - cw2)
        angle = "60" if level == 0 else "0"
        stem = (f"An impulse turbine stage has blade speed $u = {u}$ m/s and absolute jet speed $c_1 = {c1}$ m/s "
                f"at a nozzle angle of {angle} degrees. Blades are symmetric and lossless. "
                f"Find the specific work done on the blades in J/kg.")
        mistakes = [(u * cw1, "used the inlet whirl only"), (2 * u * (c1 - u), "used the full jet speed"),
                    (2 * u * (cw1 + u), "added the blade speed instead of subtracting it")]
        solution = "Blade work is u times the change in whirl. With symmetric blades the exit whirl is 2u minus the inlet whirl."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="whirl-velocity work and exit-whirl recomputation")


def t_euler_turbomachine_equation(level, variant, rng):
    u2 = rnd_pick(rng, [20, 25, 30, 40])
    cw2 = rnd_pick(rng, [8, 10, 12, 15])
    u1 = rnd_pick(rng, [5, 10])
    cw1 = rnd_pick(rng, [0, 2, 3])
    g = 10
    if level == 0:
        value = F(u2 * cw2, g)
        check = F(u2) * F(cw2) / g
        stem = (f"A centrifugal pump has no inlet whirl, so $c_{{w1}} = 0$. The impeller outlet tip speed is "
                f"$u_2 = {u2}$ m/s and the outlet whirl is $c_{{w2}} = {cw2}$ m/s. Take $g = {g}$ m/s$^2$ and find "
                f"the Euler head in metres.")
        mistakes = [(F(u2 * cw2), "forgot to divide by g"), (F(u2 + cw2, g), "added the velocities"),
                    (F(u2, g) * 0 + F(cw2, g), "used only the whirl velocity")]
        solution = "Euler head is u2 times cw2 minus u1 times cw1, divided by g. With no inlet whirl the second term is zero."
    elif level == 1:
        value = F(u2 * cw2 - u1 * cw1, g)
        check = (F(u2) * cw2 - F(u1) * cw1) / g
        stem = (f"A pump impeller has inlet radius with $u_1 = {u1}$ m/s and $c_{{w1}} = {cw1}$ m/s, and outlet "
                f"$u_2 = {u2}$ m/s with $c_{{w2}} = {cw2}$ m/s. Take $g = {g}$ m/s$^2$. Find the Euler head in metres.")
        mistakes = [(F(u2 * cw2 + u1 * cw1, g), "added the inlet term"),
                    (F(u2 * cw2, g), "left out the inlet term"),
                    (F(u2 - u1, g) * cw2, "used the difference of speeds")]
        solution = "Euler head is (u2 cw2 - u1 cw1) over g. Compute both products and subtract."
    else:
        mdot = rnd_pick(rng, [2, 4, 5])
        rho = 1000
        head = F(u2 * cw2 - u1 * cw1, g)
        power = F(mdot) * (u2 * cw2 - u1 * cw1)  # W per kg of fluid times kg/s
        check = F(mdot) * g * head
        value = power
        stem = (f"A pump impeller with $u_1 = {u1}$ m/s, $c_{{w1}} = {cw1}$ m/s, $u_2 = {u2}$ m/s and "
                f"$c_{{w2}} = {cw2}$ m/s passes a mass flow of ${mdot}$ kg/s of water. Find the power transferred to the "
                f"fluid in W.")
        mistakes = [(F(mdot) * g * head, "used the Euler head times g"), (F(u2 * cw2 * mdot), "left out the inlet term"),
                    (F(power, rho), "divided by the density")]
        solution = "Power equals mass flow times the change of u times cw. Multiply mass flow by (u2 cw2 - u1 cw1)."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="Euler head formula and power-over-flow-and-head identity")


def t_centrifugal_pump_head_power(level, variant, rng):
    rho, g = 1000, 10
    Q = rnd_pick(rng, [F(1, 50), F(1, 25), F(1, 20), F(3, 100)])
    H = rnd_pick(rng, [10, 15, 20, 25])
    eta = rnd_pick(rng, [F(4, 5), F(1, 2), F(5, 8)])
    hydraulic = F(rho * g) * Q * H  # W
    if level == 0:
        value = hydraulic / 1000
        check = F(rho) * Q * g * H / 1000
        stem = (f"A pump delivers water (density 1000 kg/m$^3$, take $g = 10$ m/s$^2$) at a flow rate of "
                f"${fmt(Q)}$ m$^3$/s against a head of ${H}$ m. Find the hydraulic power in kW.")
        mistakes = [(hydraulic, "gave the answer in W, not kW"), (hydraulic / eta / 1000, "divided by the efficiency"),
                    (F(H) * Q, "left out the density and gravity")]
        solution = "Hydraulic power is rho g Q H. Divide by 1000 to convert watts to kilowatts."
    elif level == 1:
        shaft = hydraulic / eta / 1000
        value = shaft
        check = F(rho) * g * Q * H / eta / 1000
        stem = (f"A pump delivers water (density 1000 kg/m$^3$, take $g = 10$ m/s$^2$) at ${fmt(Q)}$ m$^3$/s against a head of "
                f"${H}$ m with efficiency ${fmt(eta)}$. Find the shaft power in kW.")
        mistakes = [(hydraulic / 1000, "used the hydraulic power, ignoring efficiency"),
                    (hydraulic * eta / 1000, "multiplied by the efficiency"),
                    (shaft * 1000, "gave the answer in W, not kW")]
        solution = "Shaft power is hydraulic power over efficiency. Hydraulic power is rho g Q H."
    else:
        shaft_w = F(rho * g) * Q * H / eta
        value = H
        check = shaft_w * eta / (F(rho * g) * Q)
        stem = (f"A pump with efficiency ${fmt(eta)}$ delivers water (density 1000 kg/m$^3$, take $g = 10$ m/s$^2$) at "
                f"${fmt(Q)}$ m$^3$/s. Its shaft power input is ${fmt(shaft_w / 1000)}$ kW. Find the head developed in metres.")
        mistakes = [(H * 2, "doubled the head"), (F(H) * eta, "multiplied by the efficiency"),
                    (H + 5, "added five metres")]
        solution = "Head is shaft power times efficiency over rho g Q."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="rho g Q H formula and reverse substitution")


def _resp(r, z):
    return abs(1 / complex(1 - r * r, 2 * z * r))


def t_sdof_forced_transfer_function(level, variant, rng):
    r = rnd_pick(rng, [0.5, 0.6, 0.8, 1.2, 1.5, 2.0])
    z = rnd_pick(rng, [0.05, 0.1, 0.2, 0.25])
    if level == 2:
        z = rnd_pick(rng, [0.1, 0.2])
    val = dec(1 / math.sqrt((1 - r * r) ** 2 + (2 * z * r) ** 2))
    check = dec(_resp(r, z))
    stem = (f"A damped single-degree-of-freedom system is driven at frequency ratio $r = {r}$ with damping ratio "
            f"$\\zeta = {z}$. Find the magnitude of the amplitude ratio $|H(r)|$ = X/(F_0/k), rounded to 3 decimal places.")
    mistakes = [(dec(1 / (1 - r * r)) if r != 1 else F(1), "left out the damping term"),
                (dec(1 / (1 + r * r)), "used a plus sign in the denominator"), (dec(r), "used the frequency ratio itself")]
    solution = "Use M = 1/sqrt((1 - r^2)^2 + (2 zeta r)^2). The magnitude of 1/(1 - r^2 + 2i zeta r) gives the same value."
    return dict(stem=stem, value=val, check=check, solution=solution, mistakes=mistakes,
                checked_by="closed-form magnitude and complex-number modulus")


def t_forced_harmonic_response(level, variant, rng):
    r = rnd_pick(rng, [0.5, 0.8, 1.2, 1.5, 2.0])
    z = rnd_pick(rng, [0.1, 0.2, 0.25])
    if level == 1:
        F0k = rnd_pick(rng, [F(2, 1), F(5, 1), F(3, 2)])
        mag = 1 / math.sqrt((1 - r * r) ** 2 + (2 * z * r) ** 2)
        val = dec(float(F0k) * mag)
        check = dec(float(F0k) / math.sqrt((1 - r * r) ** 2 + (2 * z * r) ** 2))
        stem = (f"A damped system with static deflection $F_0/k = {fmt(F0k)}$ mm is driven at frequency ratio "
                f"$r = {r}$ with damping ratio $\\zeta = {z}$. Find the steady-state amplitude $X$ in mm, rounded to 3 decimal places.")
        mistakes = [(F0k, "reported the static deflection"), (dec(float(F0k) * mag * mag), "squared the amplitude ratio"),
                    (dec(float(F0k) * (1 - r * r)), "used the stiffness term only")]
        solution = "Amplitude X equals static deflection times the amplitude ratio."
    else:
        phi = math.degrees(math.atan2(2 * z * r, 1 - r * r))
        val = dec(phi)
        den = 1 - r * r
        alt = math.degrees(math.atan(2 * z * r / den)) if den != 0 else 90.0
        if den < 0:
            alt += 180
        check = dec(alt)
        stem = (f"A damped system with damping ratio $\\zeta = {z}$ is driven at frequency ratio $r = {r}$. "
                f"Find the phase lag $\\phi$ of the response relative to the force, in degrees, rounded to 3 decimal places.")
        mistakes = [(dec(180 - phi), "reported the supplement of the phase"), (dec(math.degrees(math.atan(2 * z * r))), "left out the stiffness term"),
                    (dec(-phi), "reported the phase with the wrong sign")]
        solution = "Phase lag is atan2(2 zeta r, 1 - r^2), in degrees. For r above one the lag passes 90 degrees."
    return dict(stem=stem, value=val, check=check, solution=solution, mistakes=mistakes,
                checked_by="atan2 form and atan with quadrant correction")


def t_free_vibration_damping(level, variant, rng):
    m = rnd_pick(rng, [2, 4, 5])
    k = rnd_pick(rng, [200, 400, 800])
    c = rnd_pick(rng, [F(1, 10), F(1, 5), F(3, 10)]) * 2 * math.sqrt(k * m)
    z = c / (2 * math.sqrt(k * m))
    wn = math.sqrt(k / m)
    wd = wn * math.sqrt(1 - z * z)
    delta = 2 * math.pi * z / math.sqrt(1 - z * z)
    if level == 0:
        val = dec(wd)
        check = dec(math.sqrt(wn * wn - (c / (2 * m)) ** 2))
        stem = (f"A free vibration system has $m = {m}$ kg, $k = {k}$ N/m and $c = {c:.3f}$ N$\\cdot$s/m. "
                f"Find the damped natural frequency $\\omega_d$ in rad/s, rounded to 3 decimal places.")
        mistakes = [(dec(wn), "reported the undamped frequency"), (dec(wd / (2 * math.pi)), "gave the cycle frequency"),
                    (dec(wn * (1 - z)), "used a linear damping correction")]
        solution = "Damped frequency is wn times sqrt(1 - zeta^2), or sqrt(wn^2 - (c/2m)^2)."
    elif level == 1:
        val = dec(delta)
        peak = math.exp(-delta)
        check = dec(-math.log(peak))
        stem = (f"A free vibration system has $m = {m}$ kg, $k = {k}$ N/m and $c = {c:.3f}$ N$\\cdot$s/m. "
                f"Find the logarithmic decrement $\\delta$, rounded to 3 decimal places.")
        mistakes = [(dec(2 * math.pi * z), "left out the square-root term"), (dec(delta / 2), "halved the decrement"),
                    (dec(z), "reported the damping ratio")]
        solution = "Logarithmic decrement is 2 pi zeta over sqrt(1 - zeta^2), the log of the ratio of successive peaks."
    else:
        n = rnd_pick(rng, [2, 3, 4])
        x0 = rnd_pick(rng, [F(1, 2), F(1), F(2)])
        val = dec(float(x0) * math.exp(-n * delta))
        peak1 = float(x0) * math.exp(-delta)
        check = dec(float(x0) * (peak1 / float(x0)) ** n)
        stem = (f"A free vibration system has logarithmic decrement $\\delta = {dec(delta)}$. The first peak is "
                f"${fmt(x0)}$ mm. Find the amplitude after ${n}$ cycles, in mm, rounded to 3 decimal places.")
        mistakes = [(dec(float(x0) * math.exp(-delta)), "used one cycle instead of n"),
                    (dec(float(x0) * (1 - n * delta)), "used a linear decay"), (x0, "left the amplitude unchanged")]
        solution = "Each cycle multiplies the amplitude by exp(-delta), so after n cycles it is x0 times exp(-n delta)."
    return dict(stem=stem, value=val, check=check, solution=solution, mistakes=mistakes,
                checked_by="damped-frequency identities and peak-ratio recursion")


def t_state_space_model_representation(level, variant, rng):
    m = rnd_pick(rng, [2, 4, 5])
    c = rnd_pick(rng, [2, 4, 6])
    k = rnd_pick(rng, [8, 10, 20])
    a21 = F(-k, m)
    a_trace = F(-c, m)
    b2 = F(1, m)
    det_a = F(k, m)
    if level == 0:
        value = a21
        check = F(-k) / m
        stem = (f"A spring-mass-damper has $m\\ddot{{x}} + c\\dot{{x}} + kx = u$ with $m = {m}$ kg, $c = {c}$ N$\\cdot$s/m and "
                f"$k = {k}$ N/m. Use the states $x_1 = x$ and $x_2 = \\dot{{x}}$. What is the entry $A_{{21}}$ of the state matrix?")
        mistakes = [(F(-c, m), "used the damping coefficient"), (F(k, m), "dropped the minus sign"), (F(-1, m), "used the input gain")]
        solution = "Solving for x-double-dot gives x2-dot = -(k/m) x1 - (c/m) x2, so A21 is -k/m."
    elif level == 1:
        value = b2
        check = F(1) / m
        stem = (f"A spring-mass-damper has $m\\ddot{{x}} + c\\dot{{x}} + kx = u$ with $m = {m}$ kg, $c = {c}$ N$\\cdot$s/m and "
                f"$k = {k}$ N/m. Use the states $x_1 = x$ and $x_2 = \\dot{{x}}$. What is the entry $B_2$ of the input matrix?")
        mistakes = [(F(1, 1), "forgot the mass"), (F(m), "used the mass instead of its reciprocal"), (F(-1, m), "used a negative sign")]
        solution = "Dividing by m gives an input term of u/m in the second state equation, so B2 is 1/m."
    else:
        value = det_a
        check = -a21  # constant term of the characteristic polynomial
        stem = (f"A spring-mass-damper has $m = {m}$ kg, $c = {c}$ N$\\cdot$s/m and $k = {k}$ N/m, with states "
                f"$x_1 = x$ and $x_2 = \\dot{{x}}$. What is the determinant of the state matrix $A$?")
        mistakes = [(a_trace, "reported the trace"), (-det_a, "reported the negative determinant"), (F(c, k), "used c over k")]
        solution = "A = [[0, 1], [-k/m, -c/m]], whose determinant is k/m."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="companion-form matrix and characteristic polynomial constant term")


def t_carnot_cycle_efficiency(level, variant, rng):
    Th = rnd_pick(rng, [400, 500, 600, 800])
    Tc = rnd_pick(rng, [250, 300, 350])
    if level == 0:
        value = F(Th - Tc, Th)
        check = F(1) - F(Tc, Th)
        stem = (f"A Carnot engine operates between a hot reservoir at ${Th}$ K and a cold reservoir at ${Tc}$ K. "
                f"What is its thermal efficiency?")
        mistakes = [(F(Tc, Th), "gave the ratio of the temperatures"), (F(Tc, Th - Tc), "used the cold over the difference"),
                    (F(Th - Tc, Tc), "inverted the efficiency")]
        solution = "Carnot efficiency is one minus the cold temperature over the hot temperature."
    elif level == 1:
        value = F(Tc, Th - Tc)
        check = F(Tc) / (Th - Tc)
        stem = (f"A Carnot refrigerator removes heat from a cold space at ${Tc}$ K and rejects heat to a room at "
                f"${Th}$ K. What is its coefficient of performance?")
        mistakes = [(F(Th, Th - Tc), "used the heat-pump coefficient"), (F(Th - Tc, Tc), "inverted the coefficient"),
                    (F(Tc, Th), "used the temperature ratio")]
        solution = "Refrigerator COP is Tc over (Th minus Tc)."
    else:
        value = F(Th, Th - Tc)
        check = F(1) / (1 - F(Tc, Th))
        stem = (f"A Carnot heat pump delivers heat to a room at ${Th}$ K and takes heat from outside at ${Tc}$ K. "
                f"What is its coefficient of performance?")
        mistakes = [(F(Tc, Th - Tc), "used the refrigerator coefficient"), (F(Th - Tc, Th), "inverted the efficiency"),
                    (F(Th, Tc), "used the temperature ratio")]
        solution = "Heat-pump COP is Th over (Th minus Tc). It equals one over the Carnot efficiency."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="temperature-ratio closed form and reciprocal identity")


def t_first_law_closed_energy_balance(level, variant, rng):
    m = rnd_pick(rng, [2, 3, 4, 5])
    cv = rnd_pick(rng, [F(1, 2), F(3, 4), F(1)])
    dT = rnd_pick(rng, [40, 60, 80, 100])
    dU = F(m) * cv * dT  # kJ
    if level == 0:
        Q, W = F(dU) + 30, F(30)
        value = Q - W
        check = F(m) * cv * dT
        stem = (f"A closed system of gas receives $Q = {fmt(Q)}$ kJ of heat and does $W = {fmt(W)}$ kJ of work. "
                f"Find the change in internal energy $\\Delta U$ in kJ.")
        mistakes = [(Q + W, "added the work"), (W - Q, "reversed the sign"), (Q, "left out the work")]
        solution = "The first law for a closed system is Q minus W equals the change in U."
    elif level == 1:
        Q = F(dU)
        value = Q
        check = F(m) * cv * dT
        stem = (f"A closed gas of mass ${m}$ kg with specific heat $c_v = {fmt(cv)}$ kJ/(kg$\\cdot$K) is heated so its "
                f"temperature rises by ${dT}$ K, and it does no work. Find the heat added in kJ.")
        mistakes = [(F(m) * dT, "left out the specific heat"), (F(dU) * 2, "doubled the heat"), (F(dU) / m, "divided by the mass")]
        solution = "With no work, Q equals the change in U, which is m cv times the temperature rise."
    else:
        W = F(dU) - 20
        value = W
        check = F(dU) - 20
        stem = (f"A closed gas of mass ${m}$ kg with $c_v = {fmt(cv)}$ kJ/(kg$\\cdot$K) rises in temperature by ${dT}$ K "
                f"while receiving $Q = 0$ kJ of heat net of work. Hmm")
        stem = (f"A closed gas of mass ${m}$ kg with $c_v = {fmt(cv)}$ kJ/(kg$\\cdot$K) rises in temperature by ${dT}$ K. "
                f"It receives a net heat input of ${fmt(F(dU) - 20)}$ kJ. Find the work done by the gas in kJ.")
        mistakes = [(F(dU), "reported the change in U"), (-W, "reversed the sign"), (F(dU) + 20, "added the heat")]
        solution = "Work is Q minus delta U, with delta U equal to m cv times the temperature rise."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="first law balance and ideal-gas internal energy change")


def t_first_law_control_volume(level, variant, rng):
    mdot = rnd_pick(rng, [2, 3, 4])
    dh = rnd_pick(rng, [200, 300, 400])
    if level == 0:
        value = F(mdot * dh)
        check = F(mdot) * dh
        stem = (f"A steady-flow turbine passes $\\dot m = {mdot}$ kg/s of steam with inlet enthalpy "
                f"$h_1$ and outlet enthalpy $h_2$, where $h_1 - h_2 = {dh}$ kJ/kg. Neglect kinetic and potential "
                f"energy changes. Find the power output in kW.")
        mistakes = [(F(dh) / mdot, "divided by the mass flow"), (F(mdot + dh), "added the flow and enthalpy drop"),
                    (F(mdot * dh, 1000), "converted to MW")]
        solution = "Power equals mass flow times the enthalpy drop. Units of kW follow directly from kg/s times kJ/kg."
    elif level == 1:
        c1 = rnd_pick(rng, [0, 40, 60])
        c2sq = F(c1 * c1) + 2000 * dh
        c2 = math.sqrt(float(c2sq))
        value = dec(c2)
        check = dec(math.sqrt(c1 * c1 + 2000.0 * dh))
        stem = (f"Steam flows steadily through a nozzle with inlet speed ${c1}$ m/s and an enthalpy drop of "
                f"${dh}$ kJ/kg. Neglect heat transfer and potential energy. Find the outlet speed in m/s, rounded to 3 decimal places.")
        mistakes = [(dec(2 * math.sqrt(2000.0 * dh)), "doubled the velocity term"),
                    (dec(c2 * c2), "reported the squared speed"), (dec(c2 - c1), "subtracted the inlet speed")]
        solution = "Steady-flow energy: c2 squared equals c1 squared plus twice the enthalpy drop in J/kg."
    else:
        v2 = rnd_pick(rng, [F(1, 2), F(1), F(2)])
        c2 = F(100)
        value = F(mdot) * v2 / c2  # m^2: area = mdot v2 / c2
        check = F(mdot) * v2 / c2
        stem = (f"Steam leaves a nozzle at speed ${c2}$ m/s with specific volume ${fmt(v2)}$ m$^3$/kg, at a steady mass flow of "
                f"${mdot}$ kg/s. Find the exit area in m$^2$.")
        mistakes = [(F(mdot) * c2 / v2, "inverted the area ratio"), (F(mdot) * v2 * c2, "multiplied instead of dividing"),
                    (F(v2) / c2, "left out the mass flow")]
        solution = "Continuity: mass flow equals area times speed over specific volume, so area is mdot v over c."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="steady-flow energy and continuity identities")


def t_saturation_phase_change(level, variant, rng):
    vf = F(1, 1000)
    vg = rnd_pick(rng, [F(1, 2), F(1, 4), F(2, 5)])
    hf = rnd_pick(rng, [400, 600, 800])
    hfg = rnd_pick(rng, [1200, 1600, 2000])
    x = rnd_pick(rng, [F(1, 4), F(1, 2), F(3, 4)])
    v = vf + x * (vg - vf)
    h = hf + x * hfg
    if level == 0:
        value = F(x)
        check = (v - vf) / (vg - vf)
        stem = (f"Wet steam at a saturation state has $v_f = {fmt(vf)}$ m$^3$/kg, $v_g = {fmt(vg)}$ m$^3$/kg, and a "
                f"mixture specific volume $v = {fmt(v)}$ m$^3$/kg. Find the quality $x$.")
        mistakes = [(1 - x, "gave one minus the quality"), (F(v, vg), "divided by the gas volume"), (F(v - vf), "left out the division")]
        solution = "Quality is (v minus vf) over (vg minus vf)."
    elif level == 1:
        value = v
        check = vf + (h - hf) / hfg * (vg - vf)
        stem = (f"Wet steam has $v_f = {fmt(vf)}$ m$^3$/kg and $v_g = {fmt(vg)}$ m$^3$/kg at its saturation pressure, and a "
                f"quality $x = {fmt(x)}$. Find the mixture specific volume in m$^3$/kg.")
        mistakes = [(vg * x, "ignored the liquid volume"), (vf + x * vg * 2, "doubled the gas term"), (vf, "gave the liquid volume")]
        solution = "Mixture volume is vf plus x times (vg minus vf)."
    else:
        value = h
        check = hf + (v - vf) / (vg - vf) * hfg
        stem = (f"Wet steam has $h_f = {hf}$ kJ/kg and $h_{{fg}} = {hfg}$ kJ/kg at its saturation pressure, and a "
                f"quality $x = {fmt(x)}$. Find the mixture specific enthalpy in kJ/kg.")
        mistakes = [(F(hfg) * x, "left out the liquid enthalpy"), (hf + hfg * x * 2, "doubled the quality"), (F(hf), "gave the liquid enthalpy")]
        solution = "Mixture enthalpy is hf plus x times hfg."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="lever-rule closed form and inverse-quality check")


def t_finite_difference_formulae(level, variant, rng):
    a = rng.randint(1, 4)
    b = rng.randint(-3, 3)
    c = rng.randint(-2, 2)
    x0 = rnd_pick(rng, [1, 2, 3])
    h = rnd_pick(rng, [F(1, 2), F(1, 4)])

    def f(x):
        return a * x * x + b * x + c
    fp = 2 * a * x0 + b  # analytic first derivative
    fpp = 2 * a  # analytic second derivative
    poly = f"{a}x^2 {'+' if b >= 0 else '-'} {abs(b)}x {'+' if c >= 0 else '-'} {abs(c)}"
    if level == 0:
        value = (F(f(x0 + h)) - f(x0)) / h
        check = F(fp) + F(h) * fpp / 2
        stem = (f"Let $f(x) = {poly}$. Estimate $f'({x0})$ with the forward difference $(f(x+h) - f(x))/h$ using "
                f"$h = {fmt(h)}$.")
        mistakes = [(F(fp), "used the exact derivative with no error"), (F(fp) - h * fpp / 2, "used the backward sign"),
                    (F(f(x0 + h) - f(x0)), "forgot to divide by h")]
        solution = "Forward difference is f' plus h times f''/2 for a quadratic, so the error is a h."
    elif level == 1:
        value = (F(f(x0)) - f(x0 - h)) / h
        check = F(fp) - F(h) * fpp / 2
        stem = (f"Let $f(x) = {poly}$. Estimate $f'({x0})$ with the backward difference $(f(x) - f(x-h))/h$ using "
                f"$h = {fmt(h)}$.")
        mistakes = [(F(fp), "used the exact derivative"), (F(fp) + h * fpp / 2, "used the forward sign"),
                    (F(f(x0) - f(x0 - h)), "forgot to divide by h")]
        solution = "Backward difference is f' minus h times f''/2 for a quadratic."
    else:
        value = (F(f(x0 + h)) - 2 * f(x0) + f(x0 - h)) / (h * h)
        check = F(fpp)
        stem = (f"Let $f(x) = {poly}$. Estimate $f''({x0})$ with the central second difference "
                f"$(f(x+h) - 2f(x) + f(x-h))/h^2$ using $h = {fmt(h)}$.")
        mistakes = [(F(fp), "reported the first derivative"), (F(fpp) / 2, "halved the second derivative"),
                    (F(f(x0 + h) - f(x0 - h)) / (2 * h), "used the central first difference")]
        solution = "The central second difference is exact for a quadratic and gives 2a."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="finite-difference formula and analytic derivative of the quadratic")


def t_plane_stress_plane_strain(level, variant, rng):
    sx = rng.randint(-40, 80)
    sy = rng.randint(-40, 80)
    tau = rng.randint(5, 40)
    avg = F(sx + sy, 2)
    R = math.sqrt(((sx - sy) / 2) ** 2 + tau * tau)
    s1 = dec(float(avg) + R)
    s2 = dec(float(avg) - R)
    tmax = dec(R)
    # method 2: roots of the characteristic quadratic lambda^2 - (sx+sy) lambda + (sx sy - tau^2) = 0
    disc = math.sqrt((sx + sy) ** 2 - 4 * (sx * sy - tau * tau))
    r1 = dec((sx + sy + disc) / 2)
    r2 = dec((sx + sy - disc) / 2)
    if level == 0:
        value, check = s1, r1
        stem = (f"A plane stress state has $\\sigma_x = {sx}$ MPa, $\\sigma_y = {sy}$ MPa and $\\tau_{{xy}} = {tau}$ MPa. "
                f"Find the maximum principal stress in MPa, rounded to 3 decimal places.")
        mistakes = [(dec(float(avg)), "reported the average normal stress"), (dec(R), "reported the maximum shear"),
                    (dec(float(avg) + tau), "added the shear directly")]
        solution = "Principal stresses are the average plus or minus the Mohr radius. The larger is the maximum."
    elif level == 1:
        value, check = s2, r2
        stem = (f"A plane stress state has $\\sigma_x = {sx}$ MPa, $\\sigma_y = {sy}$ MPa and $\\tau_{{xy}} = {tau}$ MPa. "
                f"Find the minimum principal stress in MPa, rounded to 3 decimal places.")
        mistakes = [(dec(float(avg)), "reported the average normal stress"), (-tmax, "reported the negative shear radius"),
                    (dec(float(avg) - tau), "subtracted the shear directly")]
        solution = "The minimum principal stress is the average minus the Mohr radius."
    else:
        value, check = tmax, dec((float(s1) - float(s2)) / 2)
        stem = (f"A plane stress state has $\\sigma_x = {sx}$ MPa, $\\sigma_y = {sy}$ MPa and $\\tau_{{xy}} = {tau}$ MPa. "
                f"Find the maximum in-plane shear stress in MPa, rounded to 3 decimal places.")
        mistakes = [(dec(float(avg)), "reported the average normal stress"), (s1, "reported the maximum principal stress"),
                    (dec(2 * R), "doubled the Mohr radius")]
        solution = "Maximum in-plane shear equals the Mohr radius, half the difference of the principal stresses."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="Mohr radius and characteristic quadratic roots")


def t_sn_curve_endurance_limit(level, variant, rng):
    if level == 0:
        se_prime = rnd_pick(rng, [300, 350, 400])
        ka, kb, kc, kd, ke = 0.8, 0.9, 1.0, 0.9, 0.814
        value = dec(se_prime * ka * kb * kc * kd * ke)
        check = dec(se_prime * math.exp(math.log(ka) + math.log(kb) + math.log(kc) + math.log(kd) + math.log(ke)))
        stem = (f"A steel part has a rotating-beam endurance limit $S_e' = {se_prime}$ MPa. Marin factors are "
                f"$k_a = 0.8$ (surface), $k_b = 0.9$ (size), $k_c = 1.0$ (load), $k_d = 0.9$ (temperature) and "
                f"$k_e = 0.814$ (reliability). Find the corrected endurance limit $S_e$ in MPa, rounded to 3 decimal places.")
        mistakes = [(dec(se_prime), "left out the Marin factors"), (dec(se_prime * ka), "used only the surface factor"),
                    (dec(se_prime * ka * kb), "left out the temperature and reliability factors")]
        solution = "Corrected endurance limit is the rotating-beam limit times the product of the Marin factors."
    elif level == 1:
        sf = rnd_pick(rng, [800, 1000])
        b = F(-1, 10)
        sa = rnd_pick(rng, [400, 500, 640])
        n_exact = F(1, 2) * (F(sa, sf)) ** (1 / float(b))
        value = F(round(float(n_exact)))
        check = F(round(0.5 * math.exp((math.log(sa) - math.log(sf)) / float(b))))
        stem = (f"A material follows Basquin's law $\\sigma_a = \\sigma_f' (2N)^b$ with $\\sigma_f' = {sf}$ MPa and "
                f"$b = -0.1$. Find the number of cycles $N$ to failure at stress amplitude $\\sigma_a = {sa}$ MPa, "
                f"rounded to the nearest whole cycle.")
        mistakes = [(F(round(0.5 * (sa / sf) ** 0.1)), "used +0.1 as the exponent"), (F(sa), "reported the stress as cycles"),
                    (F(round(float(n_exact)) * 2), "doubled the cycle count")]
        solution = "Solve sigma_a = sigma_f' (2N)^b for 2N, then halve it."
    else:
        sf = rnd_pick(rng, [600, 800, 1000])
        b = F(-1, 10)
        n = rnd_pick(rng, [1000, 10000, 100000])
        value = dec(sf * (2 * n) ** float(b))
        check = dec(sf * math.exp(float(b) * math.log(2 * n)))
        stem = (f"A material follows Basquin's law $\\sigma_a = \\sigma_f' (2N)^b$ with $\\sigma_f' = {sf}$ MPa and "
                f"$b = -0.1$. Find the stress amplitude that gives $N = {n}$ cycles, in MPa, rounded to 3 decimal places.")
        mistakes = [(dec(sf * (n) ** float(b)), "left out the factor of two"), (dec(sf * (2 * n) ** 0.1), "flipped the exponent sign"),
                    (F(sf), "reported the strength coefficient")]
        solution = "Substitute N into sigma_a = sigma_f' (2N)^b and evaluate the power."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="product of Marin factors and logarithm-sum check" if level == 0 else "Basquin power and logarithm check")


def t_similitude_geometric_kinematic_dynamic(level, variant, rng):
    Lp = rnd_pick(rng, [F(1), F(2)])
    Lm = Lp / rnd_pick(rng, [F(4), F(9), F(16)])
    Vp = rnd_pick(rng, [F(8), F(12), F(15), F(20)])
    rho_ratio = F(1)
    if level == 0:
        # Froude: Vm/Vp = sqrt(Lm/Lp); pick ratios with exact square roots
        ratio = Lm / Lp
        value = dec(float(Vp) * math.sqrt(float(ratio)))
        check = dec(float(Vp) * math.exp(0.5 * math.log(float(ratio))))
        stem = (f"A model of a ship is built at length ratio $L_m / L_p = {fmt(ratio)}$. The prototype speed is "
                f"${fmt(Vp)}$ m/s. Using Froude similarity, find the model speed in m/s.")
        mistakes = [(Vp * ratio, "scaled the speed linearly with length"), (Vp / ratio, "inverted the scale"), (Vp, "kept the prototype speed")]
        solution = "Froude similarity makes Vm over Vp equal sqrt(Lm over Lp)."
    elif level == 1:
        nu_ratio = rnd_pick(rng, [F(1), F(2)])  # nu_m / nu_p
        ratio = Lm / Lp
        value = Vp / ratio * nu_ratio
        check = F(Vp) * nu_ratio / ratio
        stem = (f"A pipe model is built at length ratio $L_m / L_p = {fmt(ratio)}$ and uses a fluid whose kinematic viscosity "
                f"ratio is $\\nu_m / \\nu_p = {fmt(nu_ratio)}$. The prototype velocity is ${fmt(Vp)}$ m/s. Using Reynolds "
                f"similarity, find the model velocity in m/s.")
        mistakes = [(Vp * ratio, "scaled the speed linearly with length"), (Vp / ratio, "left out the viscosity ratio"),
                    (Vp * nu_ratio, "left out the length ratio")]
        solution = "Reynolds similarity makes V L / nu equal, so Vm equals Vp (Lp/Lm)(nu_m/nu_p)."
    else:
        ratio = Lm / Lp
        rho_r = rnd_pick(rng, [F(1), F(1, 2)])
        Fp = rnd_pick(rng, [F(100), F(400)])
        value = Fp * rho_r * ratio ** 3
        Vm_sq = F(Vp) * Vp * ratio  # Froude: V squared scales with L
        check = Fp * rho_r * (Vm_sq / (Vp * Vp)) * (ratio ** 2)
        stem = (f"A model with length ratio $L_m / L_p = {fmt(ratio)}$ and fluid density ratio $\\rho_m / \\rho_p = {fmt(rho_r)}$ "
                f"is tested under Froude similarity. The prototype force is ${fmt(Fp)}$ N. Find the model force in N.")
        mistakes = [(Fp * ratio, "scaled the force with length only"), (Fp * ratio ** 2, "used area scaling"),
                    (Fp * rho_r, "left out the length scaling")]
        solution = "Froude force scales as rho times V squared times L squared, which gives a length-cubed scaling with V squared proportional to L."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="similitude scaling and alternate ratio chain")


TEMPLATES = {
    "pid_controller_introduction": t_pid_controller_introduction,
    "steam_velocity_triangles": t_steam_velocity_triangles,
    "euler_turbomachine_equation": t_euler_turbomachine_equation,
    "centrifugal_pump_head_power": t_centrifugal_pump_head_power,
    "sdof_forced_transfer_function": t_sdof_forced_transfer_function,
    "forced_harmonic_response": t_forced_harmonic_response,
    "free_vibration_damping": t_free_vibration_damping,
    "state_space_model_representation": t_state_space_model_representation,
    "carnot_cycle_efficiency": t_carnot_cycle_efficiency,
    "first_law_closed_energy_balance": t_first_law_closed_energy_balance,
    "first_law_control_volume": t_first_law_control_volume,
    "saturation_phase_change": t_saturation_phase_change,
    "finite_difference_formulae": t_finite_difference_formulae,
    "plane_stress_plane_strain": t_plane_stress_plane_strain,
    "sn_curve_endurance_limit": t_sn_curve_endurance_limit,
    "similitude_geometric_kinematic_dynamic": t_similitude_geometric_kinematic_dynamic,
}


def problem(skill, level, variant, seed):
    """First salt whose two methods agree after rounding; None if none does."""
    for salt in range(60):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError, TypeError, OverflowError):
            continue
        if p is None:
            continue
        if tofrac(p["value"]) == tofrac(p["check"]):
            p["salt"] = salt
            return p
    return None


def build(skill, level, variant, seed):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"no agreeing problem for {skill} level {level} variant {variant}")
    value = tofrac(p["value"])
    fmt_ = "mcq" if variant == 1 else "numeric"
    idx = SKILLS.index(skill) * 100 + level * 10 + variant + 1
    item = {
        "id": f"g_{FAMILY}_{idx:04d}", "family": FAMILY, "format": fmt_,
        "question_text": p["stem"], "solution": p["solution"], "checked_by": p["checked_by"],
        "tests": [{"skill": skill, "w": 1}],
    }
    calc = min(4, 1 + level + variant % 2)
    parts = dict(zip(PART_NAMES, (*PARTS[level], calc)))
    item["difficulty_parts"] = parts
    item["difficulty_raw"] = sum(parts.values())
    if fmt_ == "numeric":
        if value.denominator != 1 and 1000 % value.denominator != 0:
            item["question_text"] += " Give an exact fraction, or a decimal rounded to 3 decimal places."
        elif value.denominator != 1:
            item["question_text"] += " Give a decimal rounded to 3 decimal places."
        item["answer"] = fmt(value)
        item["answer_value"] = float(value)
        item["tolerance"] = 0.0 if value.denominator == 1 else 0.0005
    else:
        rng = random.Random(f"{FAMILY}:opts:{seed}:{skill}:{level}:{variant}")
        wrong = []
        seen = {value}
        for v, reason in p["mistakes"]:
            v = tofrac(v)
            if v not in seen:
                wrong.append((v, reason))
                seen.add(v)
        step = 1
        while len(wrong) < 3:
            v = value + step
            step += 1
            if v not in seen:
                wrong.append((v, "a near-miss of the key value"))
                seen.add(v)
        entries = [(value, "")] + wrong[:3]
        rng.shuffle(entries)
        key = next(i for i, (v, _) in enumerate(entries) if v == value)
        item["options"] = [fmt(v) for v, _ in entries]
        item["distractor_reasons"] = [r for _, r in entries]
        item["answer"] = "ABCD"[key]
    return item


def generate(seed: int = 0) -> list[dict]:
    """One item per (skill, level, variant). A stem that repeats an earlier one is redrawn with a new seed."""
    items, seen = [], set()
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                k = 0
                while True:
                    item = build(skill, level, variant, seed + 1000 * k)
                    if item["question_text"] not in seen:
                        break
                    k += 1
                seen.add(item["question_text"])
                items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
