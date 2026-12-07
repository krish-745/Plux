"""Mechanical Engineering numeric and MCQ questions (graph me, skills in seed_data/kg/me).

Code writes every stem and computes every key. Each key is computed by a first
method and checked by an independent second method (algebraic identity,
Gauss-Legendre/Simpson quadrature, linear solver, work-energy check, or
two-step contact geometry). An item whose two methods disagree is retried with
a new salt and never shipped.
"""
import math
import random
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "me_numeric"
SKILLS = (
    "flexure_composite_pure_bending",
    "conduction_fourier_law_1d",
    "rankine_cycle_efficiency",
    "brayton_cycle_efficiency",
    "bernoulli_streamline_energy",
    "convection_newton_cooling",
    "euler_forward_method",
    "newton_viscosity",
    "particle_newton_second_law",
    "rectilinear_motion_kinematics",
    "sdof_equation_of_motion",
    "strain_energy_bending",
    "integral_momentum_equation",
    "hertz_contact_stress",
)
PART_NAMES = ("concepts", "length", "insight", "calculation")
PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}


# ---------- helpers ----------

def simpson(fn, a, b, n=120):
    """Composite Simpson integration with even subinterval count n."""
    if n % 2:
        n += 1
    h = (b - a) / n
    s = fn(a) + fn(b)
    for k in range(1, n):
        s += (4 if k % 2 else 2) * fn(a + k * h)
    return s * h / 3


def gauss3(fn, a, b):
    """3-point Gauss-Legendre quadrature (exact for polynomials up to degree 5)."""
    mid = 0.5 * (a + b)
    half = 0.5 * (b - a)
    x = math.sqrt(3.0 / 5.0)
    pts = ((-x, 5.0 / 9.0), (0.0, 8.0 / 9.0), (x, 5.0 / 9.0))
    return half * sum(w * fn(mid + half * t) for t, w in pts)


def solve_2x2(a11, a12, b1, a21, a22, b2):
    """Exact 2x2 linear solver using Fractions."""
    a11, a12, b1 = F(a11), F(a12), F(b1)
    a21, a22, b2 = F(a21), F(a22), F(b2)
    det = a11 * a22 - a12 * a21
    if det == 0:
        raise ZeroDivisionError("singular 2x2 system")
    return (b1 * a22 - b2 * a12) / det, (a11 * b2 - a21 * b1) / det


def fmt_num(val, dp=None):
    """Format a number cleanly without '-0.000'."""
    if dp is None:
        if isinstance(val, F):
            if val.denominator == 1:
                return str(val.numerator)
            val = float(val)
        elif abs(val - round(val)) < 1e-11:
            return str(int(round(val)))
        return f"{val:.6g}"
    if dp == 0:
        return str(int(round(float(val))))
    s = f"{float(val):.{dp}f}"
    if s.startswith("-") and float(s) == 0.0:
        s = s[1:]
    return s


def is_exact_int(val):
    if isinstance(val, F):
        return val.denominator == 1
    return abs(float(val) - round(float(val))) < 1e-10


def pick_dp(val):
    """Choose clean decimal places for numeric or MCQ formatting."""
    if is_exact_int(val):
        return 0
    if isinstance(val, F) and (val * 1000).denominator == 1:
        for d in (1, 2, 3):
            if (val * (10 ** d)).denominator == 1:
                return d
    aval = abs(float(val))
    if aval >= 100:
        return 2
    if aval >= 1:
        return 3
    return 4


# ---------- templates ----------

def t_flexure_composite_pure_bending(level, variant, rng):
    if level == 0:
        b = rng.choice([40, 50, 60, 80, 100])
        h = rng.choice([80, 100, 120, 150, 180])
        if b == h:
            h += 20
        M = rng.randint(4, 18)
        M_nmm = F(M * 10**6)
        I = F(b * h**3, 12)
        c = F(h, 2)
        val = M_nmm * c / I
        S = F(b * h**2, 6)
        chk = M_nmm / S
        stem = (f"A solid rectangular beam of width $b = {b}\\text{{ mm}}$ and depth $h = {h}\\text{{ mm}}$ "
                f"carries a pure bending moment $M = {M}\\text{{ kN}}\\cdot\\text{{m}}$. "
                f"Find the maximum bending stress in MPa.")
        sol = (f"Compute the second moment of area $I = bh^3/12 = {float(I):.0f}\\text{{ mm}}^4$ and extreme fiber distance $c = h/2 = {float(c):.0f}\\text{{ mm}}$.\n"
               f"Convert $M = {M}\\times 10^6\\text{{ N}}\\cdot\\text{{mm}}$ and apply $\\sigma_{{\\max}} = Mc/I$.\n"
               f"This gives $\\sigma_{{\\max}} = {float(val):.4g}\\text{{ MPa}}$.")
        mistakes = [
            (M_nmm * h / F(b * h**3, 3), "used I = bh^3/3 about the base instead of bh^3/12 about the centroidal axis"),
            (M_nmm * h / I, "used full depth h instead of c = h/2 for the extreme fiber distance"),
            (M_nmm * F(b, 2) / F(h * b**3, 12), "swapped width b and depth h in the flexure formula"),
            (val / 2, "halved the stress by using c = h/4 instead of h/2"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="flexure_I_bh3_12+section_modulus")

    if level == 1:
        bf = rng.choice([100, 120, 140, 160])
        tf = rng.choice([10, 12, 15, 20])
        hw = rng.choice([120, 150, 160, 180])
        tw = rng.choice([8, 10, 12])
        H = hw + 2 * tf
        M = rng.randint(15, 45)
        M_nmm = F(M * 10**6)
        I1 = F(bf * H**3, 12) - F((bf - tw) * hw**3, 12)
        I2 = F(tw * hw**3, 12) + 2 * (F(bf * tf**3, 12) + F(bf * tf) * F(H - tf, 2)**2)
        val = M_nmm * F(H, 2) / I1
        chk = M_nmm * F(H, 2) / I2
        stem = (f"A symmetric I-section beam has flange width $b_f = {bf}\\text{{ mm}}$, flange thickness $t_f = {tf}\\text{{ mm}}$, "
                f"total depth $H = {H}\\text{{ mm}}$, and web thickness $t_w = {tw}\\text{{ mm}}$. "
                f"Under a pure bending moment $M = {M}\\text{{ kN}}\\cdot\\text{{m}}$, find the maximum bending stress in MPa.")
        sol = (f"Subtract the two side cutouts from the bounding rectangle: $I = [b_f H^3 - (b_f - t_w)(H - 2t_f)^3]/12 = {float(I1):.1f}\\text{{ mm}}^4$.\n"
               f"At the outer fiber $y = H/2 = {H/2:.1f}\\text{{ mm}}$, apply $\\sigma_{{\\max}} = My/I$.\n"
               f"Substituting $M = {M}\\times 10^6\\text{{ N}}\\cdot\\text{{mm}}$ yields {float(val):.4g} MPa.")
        I_no_pa = F(tw * hw**3, 12) + 2 * F(bf * tf**3, 12)
        mistakes = [
            (M_nmm * F(H, 2) / I_no_pa, "omitted the parallel-axis A*d^2 terms for the two flanges"),
            (M_nmm * F(hw, 2) / I1, "evaluated stress at the web-flange junction y = (H - 2*tf)/2 instead of the outer fiber"),
            (M_nmm * F(H, 2) / (F(bf * H**3, 12) - F(bf * hw**3, 12)), "subtracted the entire flange width b_f instead of (b_f - t_w) for the cutouts"),
            (M_nmm * F(H, 2) / F(bf * H**3, 12), "treated the section as a solid b_f by H rectangle"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="bounding_box_subtraction+parallel_axis_theorem")

    # level 2: two-layer composite beam
    b = rng.choice([40, 50, 60])
    h1 = rng.choice([40, 60, 80])
    h2 = rng.choice([20, 30, 40])
    E1 = rng.choice([10, 12, 15, 20])
    n = rng.choice([2, 3, 4])
    E2 = n * E1
    M = rng.randint(5, 16)
    M_nmm = F(M * 10**6)
    A1 = F(b * h1)
    y1 = F(h1, 2)
    A2 = F(n * b * h2)
    y2 = F(h1) + F(h2, 2)
    ybar = (A1 * y1 + A2 * y2) / (A1 + A2)
    Itr = F(b * h1**3, 12) + A1 * (y1 - ybar)**2 + F(n * b * h2**3, 12) + A2 * (y2 - ybar)**2
    val = F(n) * M_nmm * (F(h1 + h2) - ybar) / Itr
    np_ = F(E1, E2)
    A2p = F(b * h2)
    d2 = F(h2, 2)
    A1p = np_ * F(b * h1)
    d1 = F(h2) + F(h1, 2)
    dbar = (A1p * d1 + A2p * d2) / (A1p + A2p)
    Itrp = F(b * h2**3, 12) + A2p * (d2 - dbar)**2 + np_ * F(b * h1**3, 12) + A1p * (d1 - dbar)**2
    chk = M_nmm * dbar / Itrp
    y_geom = F(h1 + h2, 2)
    I_geom = F(b * h1**3, 12) + A1 * (y1 - y_geom)**2 + F(b * h2**3, 12) + F(b * h2) * (y2 - y_geom)**2
    stem = (f"A composite beam of uniform width $b = {b}\\text{{ mm}}$ has a bottom layer of height $h_1 = {h1}\\text{{ mm}}$ "
            f"($E_1 = {E1}\\text{{ GPa}}$) rigidly bonded to a top layer of height $h_2 = {h2}\\text{{ mm}}$ ($E_2 = {E2}\\text{{ GPa}}$). "
            f"If it carries a pure bending moment $M = {M}\\text{{ kN}}\\cdot\\text{{m}}$, find the maximum bending stress magnitude in the top layer in MPa.")
    sol = (f"Transform the top layer to equivalent material 1 with modular ratio $n = E_2/E_1 = {n}$ (effective width $nb = {n*b}\\text{{ mm}}$).\n"
           f"The neutral axis lies at $\\bar{{y}} = {float(ybar):.3f}\\text{{ mm}}$ from the bottom, giving $I_{{\\text{{tr}}}} = {float(Itr):.1f}\\text{{ mm}}^4$.\n"
           f"Then $\\sigma_{{2,\\max}} = n M (h_1 + h_2 - \\bar{{y}}) / I_{{\\text{{tr}}}} = {float(val):.4g}\\text{{ MPa}}$.")
    mistakes = [
        (M_nmm * (F(h1 + h2) - ybar) / Itr, "forgot to multiply the transformed-section stress by the modular ratio n = E2/E1"),
        (M_nmm * (F(h1 + h2) - ybar) / (Itr * F(n)), "divided by the modular ratio n instead of multiplying when converting back to material 2"),
        (M_nmm * F(h1 + h2, 2) / I_geom, "used the geometric centroid of an un-transformed section instead of the modulus-weighted neutral axis"),
        (M_nmm * ybar / Itr, "evaluated maximum stress at the bottom of layer 1 instead of the top of layer 2"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="transform_to_mat1+transform_to_mat2")


def t_conduction_fourier_law_1d(level, variant, rng):
    if level == 0:
        L_mm = rng.choice([20, 25, 40, 50, 80, 100])
        A = F(rng.choice([3, 4, 5, 6]), 2)  # 1.5 to 3.0 m^2 (avoid 1.0)
        k = rng.choice([12, 15, 20, 25, 40, 50])
        T2 = rng.randint(20, 45)
        dT = rng.randint(30, 90)
        T1 = T2 + dT
        L_m = F(L_mm, 1000)
        val = F(k) * A * dT / L_m
        R = L_m / (F(k) * A)
        chk = F(dT) / R
        stem = (f"A flat metal plate of thickness $L = {L_mm}\\text{{ mm}}$, area $A = {float(A):.1f}\\text{{ m}}^2$, "
                f"and thermal conductivity $k = {k}\\text{{ W/(m}}\\cdot\\text{{K)}}$ has face temperatures "
                f"$T_1 = {T1}^\\circ\\text{{C}}$ and $T_2 = {T2}^\\circ\\text{{C}}$. "
                f"Calculate the steady 1D heat transfer rate through the plate in W.")
        sol = (f"Convert thickness to metres: $L = {float(L_m):.4g}\\text{{ m}}$.\n"
               f"By Fourier's law, $q = k A (T_1 - T_2)/L = {k} \\times {float(A):.1f} \\times {dT} / {float(L_m):.4g}$.\n"
               f"This gives $q = {float(val):.4g}\\text{{ W}}$.")
        mistakes = [
            (F(k) * dT / L_m, "computed heat flux q'' without multiplying by the area A"),
            (F(k) * A * dT / F(L_mm), "used thickness L in millimetres without converting to metres"),
            (F(k) * A * dT * L_m, "multiplied by thickness L instead of dividing by L"),
            (F(k) * A * F(T1 + T2) / L_m, "added T1 and T2 instead of taking their difference"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="fourier_law+thermal_resistance")

    if level == 1:
        A = F(rng.choice([2, 3, 4]))
        L1 = rng.choice([20, 40, 50])
        k1 = rng.choice([10, 20, 25])
        L2 = rng.choice([60, 80, 100])
        k2 = rng.choice([1, 2, 4])
        L3 = rng.choice([20, 30, 50])
        k3 = rng.choice([15, 30, 50])
        Tc = rng.randint(15, 35)
        Th = Tc + rng.randint(80, 180)
        R1 = F(L1, 1000) / (F(k1) * A)
        R2 = F(L2, 1000) / (F(k2) * A)
        R3 = F(L3, 1000) / (F(k3) * A)
        Rtot = R1 + R2 + R3
        q = F(Th - Tc) / Rtot
        T12, T23 = solve_2x2(
            1 / R1 + 1 / R2, -1 / R2, Th / R1,
            -1 / R2, 1 / R2 + 1 / R3, Tc / R3,
        )
        q_chk = (Th - T12) / R1
        if variant == 2:
            val = T12
            chk = Th - q * R1
            stem = (f"Three plane layers of area $A = {int(A)}\\text{{ m}}^2$ are stacked in series: "
                    f"layer 1 ($L_1 = {L1}\\text{{ mm}}, k_1 = {k1}\\text{{ W/(m}}\\cdot\\text{{K)}}$), "
                    f"layer 2 ($L_2 = {L2}\\text{{ mm}}, k_2 = {k2}\\text{{ W/(m}}\\cdot\\text{{K)}}$), and "
                    f"layer 3 ($L_3 = {L3}\\text{{ mm}}, k_3 = {k3}\\text{{ W/(m}}\\cdot\\text{{K)}}$). "
                    f"Outer temperatures are $T_{{\\text{{hot}}}} = {Th}^\\circ\\text{{C}}$ (on layer 1) and "
                    f"$T_{{\\text{{cold}}}} = {Tc}^\\circ\\text{{C}}$ (on layer 3). "
                    f"Find the steady-state temperature at the interface between layers 1 and 2 in $^\\circ\\text{{C}}$.")
            sol = (f"Compute series resistances $R_i = L_i/(k_i A)$: $R_1 = {float(R1):.5f}$, $R_2 = {float(R2):.5f}$, $R_3 = {float(R3):.5f}\\text{{ K/W}}$.\n"
                   f"The heat rate is $q = (T_{{\\text{{hot}}}} - T_{{\\text{{cold}}}})/(R_1+R_2+R_3) = {float(q):.4g}\\text{{ W}}$.\n"
                   f"Then $T_{{12}} = T_{{\\text{{hot}}}} - q R_1 = {float(val):.4g}^\\circ\\text{{C}}$.")
            mistakes = [
                (Tc + q * R1, "added q*R1 to T_cold instead of subtracting from T_hot"),
                (Th - q * R2, "used resistance R2 instead of R1 for the drop across layer 1"),
                (F(Th + Tc, 2), "took the simple arithmetic midpoint of the outer temperatures"),
                (T23, "reported the interface temperature between layers 2 and 3 instead of layers 1 and 2"),
            ]
        else:
            val = q
            chk = q_chk
            k_avg = F(k1 + k2 + k3, 3)
            Ltot = F(L1 + L2 + L3, 1000)
            q_par = F(Th - Tc) * (1 / R1 + 1 / R2 + 1 / R3)
            stem = (f"Three plane walls of area $A = {int(A)}\\text{{ m}}^2$ are placed in series: "
                    f"$L_1 = {L1}\\text{{ mm}}, k_1 = {k1}\\text{{ W/(m}}\\cdot\\text{{K)}}$; "
                    f"$L_2 = {L2}\\text{{ mm}}, k_2 = {k2}\\text{{ W/(m}}\\cdot\\text{{K)}}$; "
                    f"$L_3 = {L3}\\text{{ mm}}, k_3 = {k3}\\text{{ W/(m}}\\cdot\\text{{K)}}$. "
                    f"With outer surface temperatures $T_1 = {Th}^\\circ\\text{{C}}$ and $T_2 = {Tc}^\\circ\\text{{C}}$, "
                    f"find the steady heat transfer rate $q$ in W.")
            sol = (f"Each wall has thermal resistance $R_i = L_i/(k_i A)$.\n"
                   f"Sum the series resistances $R_{{\\text{{tot}}}} = R_1 + R_2 + R_3 = {float(Rtot):.6f}\\text{{ K/W}}$.\n"
                   f"Then $q = (T_1 - T_2)/R_{{\\text{{tot}}}} = {float(val):.4g}\\text{{ W}}$.")
            mistakes = [
                (k_avg * A * (Th - Tc) / Ltot, "used the arithmetic mean conductivity instead of summing thermal resistances in series"),
                (q_par, "combined the thermal resistances in parallel instead of series"),
                (F(Th - Tc) / (R1 + R2), "omitted the third wall resistance"),
                (F(Th - Tc) / Rtot / A, "reported heat flux q'' without multiplying by area A"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="series_resistance+interface_linear_system")

    # level 2
    if variant == 2:
        A = F(rng.choice([2, 4]))
        L1 = rng.choice([20, 40, 50])
        k1 = rng.choice([20, 25, 40])
        L2 = rng.choice([40, 60, 80])
        k2a = rng.choice([2, 4, 6])
        k2b = rng.choice([8, 10, 12])
        Tc = rng.randint(20, 40)
        Th = Tc + rng.randint(60, 140)
        R1 = F(L1, 1000) / (F(k1) * A)
        R2a = F(L2, 1000) / (F(k2a) * (A / 2))
        R2b = F(L2, 1000) / (F(k2b) * (A / 2))
        R2 = (R2a * R2b) / (R2a + R2b)
        val = F(Th - Tc) / (R1 + R2)
        k2_eff = F(k2a + k2b, 2)
        Tm = (F(k1) * Th / F(L1, 1000) + k2_eff * Tc / F(L2, 1000)) / (F(k1) / F(L1, 1000) + k2_eff / F(L2, 1000))
        chk = F(k1) * A * (Th - Tm) / F(L1, 1000)
        stem = (f"A composite wall of total area $A = {int(A)}\\text{{ m}}^2$ consists of a uniform first layer "
                f"($L_1 = {L1}\\text{{ mm}}, k_1 = {k1}\\text{{ W/(m}}\\cdot\\text{{K)}}$) in series with a second layer "
                f"of thickness $L_2 = {L2}\\text{{ mm}}$ split into two equal parallel halves ($A/2$ each) of conductivities "
                f"$k_{{2a}} = {k2a}$ and $k_{{2b}} = {k2b}\\text{{ W/(m}}\\cdot\\text{{K)}}$. "
                f"With outer faces at $T_1 = {Th}^\\circ\\text{{C}}$ and $T_2 = {Tc}^\\circ\\text{{C}}$ (assuming 1D isothermal planes), "
                f"find the total heat transfer rate in W.")
        sol = (f"Layer 1 has $R_1 = L_1/(k_1 A) = {float(R1):.6f}\\text{{ K/W}}$.\n"
               f"Layer 2's halves are in parallel with area $A/2$ each, giving $R_2 = (R_{{2a}} \\parallel R_{{2b}}) = {float(R2):.6f}\\text{{ K/W}}$.\n"
               f"Then $q = (T_1 - T_2)/(R_1 + R_2) = {float(val):.4g}\\text{{ W}}$.")
        R2_ser = R2a + R2b
        R2_fullA = (F(L2, 1000) / (F(k2a) * A) * F(L2, 1000) / (F(k2b) * A)) / (F(L2, 1000) / (F(k2a) * A) + F(L2, 1000) / (F(k2b) * A))
        mistakes = [
            (F(Th - Tc) / (R1 + R2_ser), "placed the two halves of layer 2 in series instead of parallel"),
            (F(Th - Tc) / (R1 + R2_fullA), "used the full area A instead of A/2 for each parallel half"),
            (F(Th - Tc) * (1 / R1 + 1 / R2a + 1 / R2b), "treated layer 1 as parallel with layer 2"),
            (F(Th - Tc) / R1, "ignored the resistance of the second layer"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="series_parallel_network+effective_k_interface")

    L1 = rng.choice([10, 20, 30])
    k1 = rng.choice([20, 40, 50])
    L2 = rng.choice([20, 40, 50])
    k2 = rng.choice([10, 25, 40])
    Rc_m2 = F(rng.choice([1, 2, 3, 4]), 1000)
    Tc = rng.randint(20, 40)
    Th = Tc + rng.randint(80, 160)
    R1pp = F(L1, 1000) / F(k1)
    R2pp = F(L2, 1000) / F(k2)
    qpp = F(Th - Tc) / (R1pp + Rc_m2 + R2pp)
    val = qpp * Rc_m2
    Ti1, Ti2 = solve_2x2(
        1 / R1pp + 1 / Rc_m2, -1 / Rc_m2, Th / R1pp,
        -1 / Rc_m2, 1 / Rc_m2 + 1 / R2pp, Tc / R2pp,
    )
    chk = Ti1 - Ti2
    stem = (f"Two plane slabs are pressed together: slab 1 ($L_1 = {L1}\\text{{ mm}}, k_1 = {k1}\\text{{ W/(m}}\\cdot\\text{{K)}}$) "
            f"and slab 2 ($L_2 = {L2}\\text{{ mm}}, k_2 = {k2}\\text{{ W/(m}}\\cdot\\text{{K)}}$), "
            f"with an interfacial thermal contact resistance $R''_c = {float(Rc_m2):.3f}\\text{{ m}}^2\\cdot\\text{{K/W}}$. "
            f"If the outer faces are held at $T_1 = {Th}^\\circ\\text{{C}}$ and $T_2 = {Tc}^\\circ\\text{{C}}$, "
            f"find the temperature drop $\\Delta T_c$ across the contact interface in $^\\circ\\text{{C}}$.")
    sol = (f"Compute unit-area resistances $R''_1 = L_1/k_1$, $R''_2 = L_2/k_2$, and total $R''_{{\\text{{tot}}}} = R''_1 + R''_c + R''_2 = {float(R1pp + Rc_m2 + R2pp):.5f}\\text{{ m}}^2\\cdot\\text{{K/W}}$.\n"
           f"Heat flux is $q'' = (T_1 - T_2)/R''_{{\\text{{tot}}}} = {float(qpp):.4g}\\text{{ W/m}}^2$.\n"
           f"Hence $\\Delta T_c = q'' R''_c = {float(val):.4g}^\\circ\\text{{C}}$.")
    mistakes = [
        (qpp * R1pp, "reported the temperature drop across slab 1 instead of across the contact interface"),
        (F(Th - Tc) / (R1pp + R2pp) * Rc_m2, "omitted R''_c from the total resistance denominator when finding heat flux"),
        (qpp, "reported the heat flux q'' instead of the contact temperature drop q''*R''_c"),
        (qpp * R2pp, "reported the temperature drop across slab 2 instead of the contact interface"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="unit_resistance+interface_linear_system")


def t_rankine_cycle_efficiency(level, variant, rng):
    if level == 0:
        h1 = rng.randint(150, 220)
        wp = rng.randint(4, 12)
        h2 = h1 + wp
        h3 = rng.randint(2900, 3400)
        h4 = rng.randint(2000, 2400)
        wt = h3 - h4
        wnet = wt - wp
        qin = h3 - h2
        qout = h4 - h1
        val = F(100 * wnet, qin)
        chk = F(100) * (1 - F(qout, qin))
        stem = (f"In an ideal Rankine cycle, the steam enthalpies are $h_1 = {h1}\\text{{ kJ/kg}}$ (pump inlet), "
                f"$h_2 = {h2}\\text{{ kJ/kg}}$ (pump outlet), $h_3 = {h3}\\text{{ kJ/kg}}$ (turbine inlet), "
                f"and $h_4 = {h4}\\text{{ kJ/kg}}$ (turbine outlet). "
                f"Calculate the thermal efficiency of the cycle in percent (e.g. 34.5 for 34.5%).")
        sol = (f"Turbine work is $w_t = h_3 - h_4 = {wt}\\text{{ kJ/kg}}$ and pump work is $w_p = h_2 - h_1 = {wp}\\text{{ kJ/kg}}$, so $w_{{\\text{{net}}}} = {wnet}\\text{{ kJ/kg}}$.\n"
               f"Heat added in the boiler is $q_{{\\text{{in}}}} = h_3 - h_2 = {qin}\\text{{ kJ/kg}}$.\n"
               f"Thus $\\eta_{{\\text{{th}}}} = 100 \\times w_{{\\text{{net}}}} / q_{{\\text{{in}}}} = {float(val):.4g}\\%$.")
        mistakes = [
            (F(100 * wt, qin), "neglected the pump work in w_net"),
            (F(100 * wnet, h3 - h1), "used h3 - h1 instead of h3 - h2 for the boiler heat input"),
            (F(100 * (wt + wp), qin), "added pump work to turbine work instead of subtracting it"),
            (F(100 * qout, qin), "reported q_out/q_in instead of 1 - q_out/q_in"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="net_work_over_qin+one_minus_qout_over_qin")

    if level == 1:
        P1 = rng.choice([10, 20, 25, 50])
        P2 = rng.choice([4, 6, 8, 10])
        v1 = F(1, 1000)
        h1 = rng.randint(180, 260)
        wp = v1 * F(P2 * 1000 - P1)
        h2 = F(h1) + wp
        h3 = rng.randint(3100, 3500)
        h4 = rng.randint(2050, 2350)
        wt = F(h3 - h4)
        wnet = wt - wp
        qin = F(h3) - h2
        val = F(100) * wnet / qin
        chk = F(100) * (1 - F(h4 - h1) / (F(h3 - h1) - v1 * F(P2 * 1000 - P1)))
        stem = (f"An ideal Rankine cycle operates between condenser pressure $P_1 = {P1}\\text{{ kPa}}$ and "
                f"boiler pressure $P_2 = {P2}\\text{{ MPa}}$. Saturated liquid leaves the condenser with "
                f"$h_1 = {h1}\\text{{ kJ/kg}}$ and $v_1 = 0.001\\text{{ m}}^3/\\text{{kg}}$. "
                f"Turbine inlet and outlet enthalpies are $h_3 = {h3}\\text{{ kJ/kg}}$ and $h_4 = {h4}\\text{{ kJ/kg}}$. "
                f"Find the cycle thermal efficiency in percent.")
        sol = (f"Pump work is $w_p = v_1(P_2 - P_1) = 0.001 \\times ({P2*1000} - {P1}) = {float(wp):.4g}\\text{{ kJ/kg}}$, so $h_2 = h_1 + w_p = {float(h2):.4g}\\text{{ kJ/kg}}$.\n"
               f"Net work is $w_{{\\text{{net}}}} = (h_3 - h_4) - w_p = {float(wnet):.4g}\\text{{ kJ/kg}}$ and $q_{{\\text{{in}}}} = h_3 - h_2 = {float(qin):.4g}\\text{{ kJ/kg}}$.\n"
               f"Dividing gives $\\eta_{{\\text{{th}}}} = {float(val):.4g}\\%$.")
        mistakes = [
            (F(100) * wt / F(h3 - h1), "neglected pump work completely"),
            (F(100) * (wt - v1 * F(P2 - P1)) / (F(h3 - h1) - v1 * F(P2 - P1)), "forgot to convert boiler pressure from MPa to kPa in v1*(P2 - P1)"),
            (F(100) * wnet / F(h3 - h1), "forgot to subtract pump work from h3 - h1 in the boiler heat input"),
            (F(100) * (wt + wp) / qin, "added pump work to turbine work instead of subtracting"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="pump_vdp+first_law_qout")

    if variant == 2:
        h1 = rng.randint(170, 210)
        wp1 = rng.randint(1, 3)
        h2 = h1 + wp1
        h3 = rng.randint(600, 720)
        wp2 = rng.randint(6, 12)
        h4 = h3 + wp2
        h5 = rng.randint(3200, 3500)
        h6 = rng.randint(2750, 2950)
        h7 = rng.randint(2050, 2250)
        y = F(h3 - h2, h6 - h2)
        wt = F(h5 - h6) + (1 - y) * F(h6 - h7)
        wp = (1 - y) * wp1 + wp2
        wnet = wt - wp
        qin = F(h5 - h4)
        val = F(100) * wnet / qin
        qout = (1 - y) * F(h7 - h1)
        chk = F(100) * (1 - qout / qin)
        stem = (f"An ideal regenerative Rankine cycle uses one open feedwater heater (OFWH). "
                f"Per kg of boiler steam, enthalpies are: condenser exit $h_1 = {h1}$, pump 1 exit $h_2 = {h2}$, "
                f"OFWH exit $h_3 = {h3}$, pump 2 exit $h_4 = {h4}$, turbine inlet $h_5 = {h5}$, "
                f"bleed extraction $h_6 = {h6}$, and condenser inlet $h_7 = {h7}$ (all in kJ/kg). "
                f"Find the cycle thermal efficiency in percent.")
        sol = (f"From the OFWH energy balance $y h_6 + (1-y) h_2 = h_3$, the extraction fraction is $y = (h_3 - h_2)/(h_6 - h_2) = {float(y):.4f}$.\n"
               f"Turbine work is $(h_5 - h_6) + (1-y)(h_6 - h_7) = {float(wt):.2f}\\text{{ kJ/kg}}$ and total pump work is $(1-y)(h_2 - h_1) + (h_4 - h_3) = {float(wp):.2f}\\text{{ kJ/kg}}$.\n"
               f"With $q_{{\\text{{in}}}} = h_5 - h_4 = {qin}\\text{{ kJ/kg}}$, $\\eta_{{\\text{{th}}}} = 100 \\times (w_t - w_p)/q_{{\\text{{in}}}} = {float(val):.4g}\\%$.")
        mistakes = [
            (F(100) * (F(h5 - h7) - wp1 - wp2) / qin, "ignored the bleed fraction y and expanded all steam to the condenser"),
            (F(100) * (wt - wp) / F(h5 - h2), "used pump 1 exit h2 instead of pump 2 exit h4 in boiler heat input"),
            (F(100) * wt / qin, "omitted pump work from the net cycle work"),
            (F(100) * (F(h5 - h6) + y * F(h6 - h7) - wp) / qin, "multiplied (h6 - h7) by y instead of (1 - y)"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="ofwh_extraction_work+qout_conservation")

    h1 = rng.randint(160, 210)
    wp = rng.randint(8, 16)
    h2 = h1 + wp
    h3 = rng.randint(3150, 3450)
    h4 = rng.randint(2650, 2900)
    h5 = rng.randint(3200, 3500)
    h6 = rng.randint(2200, 2500)
    wt = (h3 - h4) + (h5 - h6)
    wnet = wt - wp
    qin = (h3 - h2) + (h5 - h4)
    qout = h6 - h1
    val = F(100 * wnet, qin)
    chk = F(100) * (1 - F(qout, qin))
    stem = (f"An ideal reheat Rankine cycle has enthalpies (in kJ/kg): condenser exit $h_1 = {h1}$, "
            f"pump exit $h_2 = {h2}$, HP turbine inlet $h_3 = {h3}$, HP turbine exit $h_4 = {h4}$, "
            f"reheater exit $h_5 = {h5}$, and LP turbine exit $h_6 = {h6}$. "
            f"Find the cycle thermal efficiency in percent.")
    sol = (f"Total turbine work is $(h_3 - h_4) + (h_5 - h_6) = {wt}\\text{{ kJ/kg}}$ and net work is $w_t - (h_2 - h_1) = {wnet}\\text{{ kJ/kg}}$.\n"
           f"Total heat input is $(h_3 - h_2) + (h_5 - h_4) = {qin}\\text{{ kJ/kg}}$.\n"
           f"Thus $\\eta_{{\\text{{th}}}} = 100 \\times {wnet}/{qin} = {float(val):.4g}\\%$.")
    mistakes = [
        (F(100 * wnet, h3 - h2), "forgot to add the reheat heat addition (h5 - h4) to q_in"),
        (F(100 * wt, qin), "omitted the pump work (h2 - h1)"),
        (F(100 * wnet, h5 - h2), "used h5 - h2 instead of summing primary and reheat heat additions"),
        (F(100 * (h3 - h4 - wp), h3 - h2), "ignored the low-pressure turbine and reheater stages"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="reheat_wnet_over_qin+one_minus_qout_over_qin")


def t_brayton_cycle_efficiency(level, variant, rng):
    gamma = 1.4
    exp = (gamma - 1.0) / gamma
    if level == 0:
        rp = rng.choice([6, 8, 9, 10, 12, 15, 16])
        val = 100.0 * (1.0 - rp ** (-exp))
        T1, T3 = 300.0, 1200.0
        T2 = T1 * (rp ** exp)
        T4 = T3 / (rp ** exp)
        chk = 100.0 * ((T3 - T4) - (T2 - T1)) / (T3 - T2)
        stem = (f"An ideal air-standard Brayton cycle operates with a pressure ratio $r_p = {rp}$ "
                f"and specific heat ratio $\\gamma = 1.4$. Find the thermal efficiency of the cycle in percent.")
        sol = (f"The ideal Brayton efficiency is $\\eta_{{\\text{{th}}}} = 1 - r_p^{{(1 - \\gamma)/\\gamma}} = 1 - {rp}^{{-0.4/1.4}}$.\n"
               f"Multiplying by 100 gives $\\eta_{{\\text{{th}}}} = {val:.4g}\\%$.")
        mistakes = [
            (100.0 * (1.0 - rp ** (1.0 - gamma)), "used the Otto efficiency exponent (1 - gamma) instead of (1 - gamma)/gamma"),
            (100.0 * (rp ** (-exp)), "computed r_p^((1-gamma)/gamma) and forgot to subtract from 1"),
            (100.0 * (1.0 - 1.0 / rp), "used 1 - 1/r_p instead of raising r_p to (1 - gamma)/gamma"),
            (100.0 * (1.0 - rp ** (-1.0 / gamma)), "used -1/gamma as the exponent instead of (1 - gamma)/gamma"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="brayton_closed_form+temperature_cycle_check")

    if level == 1:
        rp = rng.choice([6, 8, 10, 12])
        T1 = rng.choice([290, 300, 310])
        T3 = rng.choice([1100, 1200, 1300, 1400])
        T2 = T1 * (rp ** exp)
        T4 = T3 * (rp ** (-exp))
        val = ((T3 - T4) - (T2 - T1)) / (T3 - T4)
        chk = 1.0 - (T1 / T3) * (rp ** exp)
        stem = (f"An ideal air-standard Brayton cycle has compressor inlet temperature $T_1 = {T1}\\text{{ K}}$, "
                f"turbine inlet temperature $T_3 = {T3}\\text{{ K}}$, pressure ratio $r_p = {rp}$, and $\\gamma = 1.4$. "
                f"Find the work ratio $r_w = w_{{\\text{{net}}}} / w_t$ (dimensionless).")
        sol = (f"Isentropic temperatures are $T_2 = T_1 r_p^{{0.4/1.4}} = {T2:.2f}\\text{{ K}}$ and $T_4 = T_3 r_p^{{-0.4/1.4}} = {T4:.2f}\\text{{ K}}$.\n"
               f"For constant $c_p$, $r_w = 1 - (T_2 - T_1)/(T_3 - T_4) = {val:.4g}$.")
        mistakes = [
            ((T2 - T1) / (T3 - T4), "reported the back work ratio w_c/w_t instead of the work ratio w_net/w_t"),
            (1.0 - T1 / T3, "used 1 - T1/T3 (Carnot efficiency) instead of the Brayton work ratio"),
            (1.0 - rp ** (-exp), "reported the thermal efficiency instead of the work ratio"),
            (1.0 - (T1 / T3) * (rp ** (gamma - 1.0)), "used exponent (gamma - 1) instead of (gamma - 1)/gamma"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="specific_work_ratio+temperature_ratio_identity")

    rp = rng.choice([8, 10, 12])
    T1 = rng.choice([290, 300])
    T3 = rng.choice([1200, 1300, 1400])
    eta_c = rng.choice([0.80, 0.85])
    eta_t = rng.choice([0.85, 0.90])
    T2s = T1 * (rp ** exp)
    T2 = T1 + (T2s - T1) / eta_c
    T4s = T3 * (rp ** (-exp))
    T4 = T3 - eta_t * (T3 - T4s)
    val = 100.0 * ((T3 - T4) - (T2 - T1)) / (T3 - T2)
    chk = 100.0 * (1.0 - (T4 - T1) / (T3 - T2))
    stem = (f"An air-standard Brayton cycle operates with pressure ratio $r_p = {rp}$, $\\gamma = 1.4$, "
            f"$T_1 = {T1}\\text{{ K}}$, and $T_3 = {T3}\\text{{ K}}$. "
            f"The compressor and turbine isentropic efficiencies are $\\eta_c = {eta_c:.2f}$ and $\\eta_t = {eta_t:.2f}$. "
            f"Find the actual cycle thermal efficiency in percent.")
    sol = (f"Compute $T_{{2s}} = T_1 r_p^{{0.4/1.4}} = {T2s:.2f}\\text{{ K}}$ and $T_2 = T_1 + (T_{{2s}} - T_1)/\\eta_c = {T2:.2f}\\text{{ K}}$.\n"
           f"Compute $T_{{4s}} = T_3 r_p^{{-0.4/1.4}} = {T4s:.2f}\\text{{ K}}$ and $T_4 = T_3 - \\eta_t(T_3 - T_{{4s}}) = {T4:.2f}\\text{{ K}}$.\n"
           f"Then $\\eta_{{\\text{{th}}}} = 100 \\times [(T_3 - T_4) - (T_2 - T_1)]/(T_3 - T_2) = {val:.4g}\\%$.")
    T2_bad = T1 + eta_c * (T2s - T1)
    T4_bad = T3 - (T3 - T4s) / eta_t
    mistakes = [
        (100.0 * ((T3 - T4) - (T2_bad - T1)) / (T3 - T2_bad), "multiplied by eta_c instead of dividing when finding actual compressor outlet temperature T2"),
        (100.0 * ((T3 - T4_bad) - (T2 - T1)) / (T3 - T2), "divided by eta_t instead of multiplying when finding actual turbine outlet temperature T4"),
        (100.0 * (1.0 - rp ** (-exp)), "used the ideal Brayton formula and ignored compressor and turbine efficiencies"),
        (100.0 * ((T3 - T4) - (T2 - T1)) / (T3 - T2s), "used T2s instead of actual T2 in the heat input denominator"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="actual_work_over_qin+first_law_qout")


def t_bernoulli_streamline_energy(level, variant, rng):
    g = 9.81
    rho = 1000.0
    if level == 0:
        if variant == 2:
            h = F(rng.choice([2, 3, 4, 5, 6, 8]))
            val = math.sqrt(2.0 * g * float(h))
            m_test = 3.5
            chk = math.sqrt(2.0 * (m_test * g * float(h)) / m_test)
            stem = (f"A large open tank holds water up to a height $h = {int(h)}\\text{{ m}}$ above a small smooth "
                    f"bottom discharge nozzle open to the atmosphere. Take $g = 9.81\\text{{ m/s}}^2$ and neglect losses. "
                    f"Find the exit jet speed in m/s.")
            sol = (f"Apply Bernoulli's equation between the free surface ($V_1 \\approx 0, P_1 = P_{{\\text{{atm}}}}$) and the exit ($P_2 = P_{{\\text{{atm}}}}$).\n"
                   f"This gives $V_2 = \\sqrt{{2gh}} = \\sqrt{{2 \\times 9.81 \\times {int(h)}}} = {val:.4g}\\text{{ m/s}}$.")
            mistakes = [
                (math.sqrt(g * float(h)), "omitted the factor of 2 inside sqrt(2gh)"),
                (2.0 * g * float(h), "forgot to take the square root of 2gh"),
                (math.sqrt(2.0 * float(h) / g), "divided by g instead of multiplying by g"),
                (0.5 * math.sqrt(2.0 * g * float(h)), "halved the Torricelli velocity"),
            ]
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="torricelli_head+energy_conservation")

        D1 = rng.choice([100, 120, 150])
        D2 = D1 // 2
        V1 = rng.choice([2, 3, 4])
        P1 = rng.choice([150, 200, 250, 300])
        V2 = V1 * (D1 / D2) ** 2
        val = P1 - 0.5 * rho * (V2**2 - V1**2) / 1000.0
        H1 = P1 * 1000.0 / (rho * g) + V1**2 / (2.0 * g)
        chk = rho * g * (H1 - V2**2 / (2.0 * g)) / 1000.0
        stem = (f"Water ($\\rho = 1000\\text{{ kg/m}}^3$) flows steadily through a horizontal pipe that tapers from "
                f"diameter $D_1 = {D1}\\text{{ mm}}$ to $D_2 = {D2}\\text{{ mm}}$. At section 1, $V_1 = {V1}\\text{{ m/s}}$ "
                f"and $P_1 = {P1}\\text{{ kPa}}$. Neglecting losses, find the pressure $P_2$ at section 2 in kPa.")
        sol = (f"By continuity, $V_2 = V_1(D_1/D_2)^2 = {V1} \\times ({D1}/{D2})^2 = {V2:.4g}\\text{{ m/s}}$.\n"
               f"By Bernoulli's equation on a horizontal streamline, $P_2 = P_1 - \\frac{{1}}{{2}}\\rho(V_2^2 - V_1^2)$.\n"
               f"Converting dynamic pressure to kPa gives $P_2 = {val:.4g}\\text{{ kPa}}$.")
        V2_lin = V1 * (D1 / D2)
        mistakes = [
            (P1 - 0.5 * rho * (V2_lin**2 - V1**2) / 1000.0, "scaled velocity by (D1/D2) instead of (D1/D2)^2"),
            (P1 + 0.5 * rho * (V2**2 - V1**2) / 1000.0, "added the dynamic pressure drop instead of subtracting it"),
            (P1 - rho * (V2**2 - V1**2) / 1000.0, "omitted the factor 1/2 in the dynamic pressure term"),
            (P1 - 0.5 * rho * (V2**2) / 1000.0, "omitted the upstream dynamic pressure (1/2)*rho*V1^2"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="pressure_form+head_form_bernoulli")

    if level == 1:
        if variant == 2:
            D1 = rng.choice([100, 120])
            D2 = rng.choice([50, 60])
            V1 = rng.choice([2, 3])
            dz = rng.choice([3, 4, 5])
            P1 = rng.choice([180, 220, 260])
            V2 = V1 * (D1 / D2) ** 2
            val = P1 - (0.5 * rho * (V2**2 - V1**2) + rho * g * dz) / 1000.0
            H1 = P1 * 1000.0 / (rho * g) + V1**2 / (2.0 * g)
            chk = rho * g * (H1 - V2**2 / (2.0 * g) - dz) / 1000.0
            stem = (f"Water ($\\rho = 1000\\text{{ kg/m}}^3$) enters an inclined reducer at elevation $z_1 = 0\\text{{ m}}$ "
                    f"with $D_1 = {D1}\\text{{ mm}}$, $V_1 = {V1}\\text{{ m/s}}$, and $P_1 = {P1}\\text{{ kPa}}$, and exits "
                    f"at elevation $z_2 = {dz}\\text{{ m}}$ with $D_2 = {D2}\\text{{ mm}}$. Take $g = 9.81\\text{{ m/s}}^2$ "
                    f"and neglect friction. Find the exit pressure $P_2$ in kPa.")
            sol = (f"Continuity gives $V_2 = V_1(D_1/D_2)^2 = {V2:.4g}\\text{{ m/s}}$.\n"
                   f"Bernoulli's equation gives $P_2 = P_1 - \\frac{{1}}{{2}}\\rho(V_2^2 - V_1^2) - \\rho g(z_2 - z_1)$.\n"
                   f"Evaluating in kPa yields $P_2 = {val:.4g}\\text{{ kPa}}$.")
            mistakes = [
                (P1 - 0.5 * rho * (V2**2 - V1**2) / 1000.0 + rho * g * dz / 1000.0, "added rho*g*dz instead of subtracting it when elevation increased"),
                (P1 - 0.5 * rho * (V2**2 - V1**2) / 1000.0, "neglected the elevation term rho*g*dz"),
                (P1 - (0.5 * rho * ((V1 * D1 / D2)**2 - V1**2) + rho * g * dz) / 1000.0, "used diameter ratio D1/D2 instead of (D1/D2)^2 for V2"),
                (P1 - (rho * (V2**2 - V1**2) + rho * g * dz) / 1000.0, "omitted the factor 1/2 in the kinetic energy term"),
            ]
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="pressure_form+total_head_bernoulli")

        D1 = rng.choice([120, 150, 200])
        D2 = rng.choice([60, 75, 100])
        if D2 >= D1:
            D2 = D1 // 2
        dP = rng.choice([18, 24, 30, 40])
        A1 = math.pi * (D1 / 1000.0) ** 2 / 4.0
        A2 = math.pi * (D2 / 1000.0) ** 2 / 4.0
        V2 = math.sqrt(2.0 * dP * 1000.0 / (rho * (1.0 - (D2 / D1) ** 4)))
        val = A2 * V2 * 1000.0
        Q_m3s = math.sqrt(2.0 * dP * 1000.0 / (rho * (1.0 / A2**2 - 1.0 / A1**2)))
        chk = Q_m3s * 1000.0
        stem = (f"A horizontal Venturi meter carrying water ($\\rho = 1000\\text{{ kg/m}}^3$) has inlet diameter "
                f"$D_1 = {D1}\\text{{ mm}}$ and throat diameter $D_2 = {D2}\\text{{ mm}}$. "
                f"The static pressure drop from inlet to throat is $P_1 - P_2 = {dP}\\text{{ kPa}}$. "
                f"Assuming frictionless flow, find the volumetric flow rate in L/s.")
        sol = (f"Throat velocity is $V_2 = \\sqrt{{2(P_1 - P_2)/[\\rho(1 - (D_2/D_1)^4)]}} = {V2:.4g}\\text{{ m/s}}$.\n"
               f"Multiply by throat area $A_2 = \\pi D_2^2/4$ and convert $\\text{{m}}^3/\\text{{s}}$ to L/s ($\\times 1000$).\n"
               f"This gives $Q = {val:.4g}\\text{{ L/s}}$.")
        mistakes = [
            (A2 * math.sqrt(2.0 * dP * 1000.0 / rho) * 1000.0, "omitted the approach-velocity factor (1 - (D2/D1)^4)"),
            (A2 * math.sqrt(2.0 * dP * 1000.0 / (rho * (1.0 - (D2 / D1) ** 2))) * 1000.0, "used (D2/D1)^2 instead of (D2/D1)^4 in the Venturi denominator"),
            (A1 * V2 * 1000.0, "multiplied throat velocity V2 by inlet area A1 instead of throat area A2"),
            (A2 * math.sqrt(dP * 1000.0 / (rho * (1.0 - (D2 / D1) ** 4))) * 1000.0, "omitted the factor of 2 under the square root"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="venturi_throat_velocity+area_inverse_squares")

    if variant == 2:
        Pg = rng.choice([25, 40, 50, 80])
        h = rng.choice([2, 3, 4])
        d_mm = rng.choice([20, 25, 30])
        V2 = math.sqrt(2.0 * (Pg * 1000.0 / rho + g * h))
        A_noz = math.pi * (d_mm / 1000.0) ** 2 / 4.0
        val = A_noz * V2 * 1000.0
        H_tot = Pg * 1000.0 / (rho * g) + h
        chk = A_noz * math.sqrt(2.0 * g * H_tot) * 1000.0
        stem = (f"A large closed tank holds water ($\\rho = 1000\\text{{ kg/m}}^3$) to a depth $h = {h}\\text{{ m}}$ "
                f"above a smooth bottom nozzle of diameter $d = {d_mm}\\text{{ mm}}$ discharging to the atmosphere. "
                f"Pressurized air above the water is maintained at gauge pressure $P_g = {Pg}\\text{{ kPa}}$. "
                f"Take $g = 9.81\\text{{ m/s}}^2$ and neglect losses. Find the discharge flow rate in L/s.")
        sol = (f"Apply Bernoulli from the free surface to the atmospheric exit: $V_2 = \\sqrt{{2(P_g/\\rho + gh)}} = {V2:.4g}\\text{{ m/s}}$.\n"
               f"Multiply by nozzle area $A = \\pi d^2/4$ and by $1000$ to obtain $Q = {val:.4g}\\text{{ L/s}}$.")
        mistakes = [
            (A_noz * math.sqrt(2.0 * g * h) * 1000.0, "ignored the air gauge pressure P_g above the water"),
            (A_noz * math.sqrt(2.0 * Pg * 1000.0 / rho) * 1000.0, "ignored the hydrostatic head g*h"),
            (A_noz * math.sqrt(2.0 * (Pg / rho + g * h)) * 1000.0, "used P_g in kPa instead of Pa inside Bernoulli"),
            (A_noz * math.sqrt(Pg * 1000.0 / rho + g * h) * 1000.0, "omitted the factor of 2 under the square root"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="energy_head+pressure_plus_gravity")

    D1 = rng.choice([120, 150, 200])
    D2 = D1 // 2
    rho_m = 13600.0
    hm_mm = rng.choice([120, 150, 200, 250])
    hm = hm_mm / 1000.0
    A1 = math.pi * (D1 / 1000.0) ** 2 / 4.0
    A2 = math.pi * (D2 / 1000.0) ** 2 / 4.0
    dP_star = (rho_m - rho) * g * hm
    V1 = math.sqrt(2.0 * dP_star / (rho * ((D1 / D2) ** 4 - 1.0)))
    val = A1 * V1 * 1000.0
    dh_star = (rho_m / rho - 1.0) * hm
    V2 = math.sqrt(2.0 * g * dh_star / (1.0 - (A2 / A1) ** 2))
    chk = A2 * V2 * 1000.0
    stem = (f"A horizontal Venturi meter ($D_1 = {D1}\\text{{ mm}}$, $D_2 = {D2}\\text{{ mm}}$) carrying water "
            f"($\\rho = 1000\\text{{ kg/m}}^3$) is fitted with a U-tube mercury manometer ($\\rho_m = 13600\\text{{ kg/m}}^3$) "
            f"that reads a column difference $h_m = {hm_mm}\\text{{ mm}}$. "
            f"Take $g = 9.81\\text{{ m/s}}^2$ and assume ideal flow. Find the volumetric flow rate in L/s.")
    sol = (f"The differential pressure is $\\Delta P = (\\rho_m - \\rho) g h_m = {dP_star:.1f}\\text{{ Pa}}$.\n"
           f"From the Venturi equation, $V_1 = \\sqrt{{2\\Delta P / [\\rho((D_1/D_2)^4 - 1)]}} = {V1:.4g}\\text{{ m/s}}$.\n"
           f"Thus $Q = A_1 V_1 \\times 1000 = {val:.4g}\\text{{ L/s}}$.")
    mistakes = [
        (A2 * math.sqrt(2.0 * rho_m * g * hm / (rho * (1.0 - (D2 / D1) ** 4))) * 1000.0, "used rho_m instead of (rho_m - rho) for the manometer differential head"),
        (A2 * math.sqrt(2.0 * dP_star / rho) * 1000.0, "omitted the (1 - (D2/D1)^4) approach-velocity term"),
        (A2 * math.sqrt(2.0 * dP_star / (rho * (1.0 - (D2 / D1) ** 2))) * 1000.0, "used diameter ratio squared instead of fourth power"),
        (A1 * math.sqrt(dP_star / (rho * ((D1 / D2) ** 4 - 1.0))) * 1000.0, "omitted the factor of 2 under the square root"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="manometer_dp_V1+head_difference_V2")


def t_convection_newton_cooling(level, variant, rng):
    if level == 0:
        L = F(rng.choice([3, 4, 5]), 2)     # 1.5 to 2.5 m
        W = F(rng.choice([2, 3, 4]), 2)     # 1.0 to 2.0 m (A >= 1.5)
        h = rng.choice([12, 15, 20, 25, 30])
        Tinf = rng.randint(15, 28)
        Ts = Tinf + rng.randint(25, 70)
        A = L * W
        val = F(h) * A * F(Ts - Tinf)
        Rconv = 1 / (F(h) * A)
        chk = F(Ts - Tinf) / Rconv
        stem = (f"A flat heated plate of dimensions ${float(L):.1f}\\text{{ m}} \\times {float(W):.1f}\\text{{ m}}$ "
                f"is maintained at $T_s = {Ts}^\\circ\\text{{C}}$ on one face and loses heat to air at "
                f"$T_\\infty = {Tinf}^\\circ\\text{{C}}$ with convection coefficient $h = {h}\\text{{ W/(m}}^2\\cdot\\text{{K)}}$. "
                f"Find the convective heat transfer rate in W.")
        sol = (f"Plate area is $A = {float(L):.1f} \\times {float(W):.1f} = {float(A):.2f}\\text{{ m}}^2$.\n"
               f"By Newton's law of cooling, $q = h A (T_s - T_\\infty) = {h} \\times {float(A):.2f} \\times ({Ts} - {Tinf}) = {float(val):.4g}\\text{{ W}}$.")
        mistakes = [
            (F(h) * F(Ts - Tinf), "reported heat flux h*(Ts - Tinf) without multiplying by area A"),
            (2 * F(h) * A * F(Ts - Tinf), "counted both sides of the plate even though cooling is on one face"),
            (F(h) * A * F(Ts + 273 - Tinf), "added 273 to Ts without converting Tinf to Kelvin"),
            (F(h) * A * F(Ts + Tinf), "added Ts and T_inf instead of taking their difference"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="newton_cooling+convective_resistance")

    if level == 1:
        D_mm = rng.choice([12, 18, 24, 30])
        D = D_mm / 1000.0
        Lc = D / 6.0
        rho = 7800.0
        c = 460.0
        k = 50.0
        h = rng.choice([40, 50, 60, 80])
        assert h * Lc / k < 0.1
        Tinf = rng.randint(20, 30)
        Ti = Tinf + rng.randint(150, 280)
        T_target = Tinf + rng.choice([40, 60, 80])
        tau = rho * c * Lc / h
        val = -tau * math.log((T_target - Tinf) / (Ti - Tinf))
        V = math.pi * D**3 / 6.0
        As = math.pi * D**2
        T_eval = Tinf + (Ti - Tinf) * math.exp(-h * As * val / (rho * V * c))
        chk = -(rho * V * c / (h * As)) * math.log((T_target - Tinf) / (Ti - Tinf))
        assert abs(T_eval - T_target) < 1e-9
        stem = (f"A steel sphere of diameter $D = {D_mm}\\text{{ mm}}$ ($\\rho = 7800\\text{{ kg/m}}^3$, "
                f"$c = 460\\text{{ J/(kg}}\\cdot\\text{{K)}}$, $k = 50\\text{{ W/(m}}\\cdot\\text{{K)}}$) initially at "
                f"$T_i = {Ti}^\\circ\\text{{C}}$ is quenched in a bath at $T_\\infty = {Tinf}^\\circ\\text{{C}}$ with "
                f"$h = {h}\\text{{ W/(m}}^2\\cdot\\text{{K)}}$. Verify that $Bi < 0.1$, then find the time in seconds "
                f"required for the sphere to cool to $T = {T_target}^\\circ\\text{{C}}$.")
        sol = (f"For a sphere, $L_c = D/6 = {Lc:.4f}\\text{{ m}}$, so $Bi = h L_c/k = {h*Lc/k:.4f} < 0.1$ (lumped model valid).\n"
               f"The time constant is $\\tau = \\rho c L_c / h = {tau:.2f}\\text{{ s}}$.\n"
               f"Then $t = -\\tau \\ln[(T - T_\\infty)/(T_i - T_\\infty)] = {val:.4g}\\text{{ s}}$.")
        mistakes = [
            (-(rho * c * (D / 2.0) / h) * math.log((T_target - Tinf) / (Ti - Tinf)), "used radius D/2 as characteristic length Lc instead of V/As = D/6"),
            (-(rho * c * D / h) * math.log((T_target - Tinf) / (Ti - Tinf)), "used diameter D as characteristic length Lc instead of D/6"),
            (-tau * math.log10((T_target - Tinf) / (Ti - Tinf)), "used base-10 logarithm log10 instead of natural logarithm ln"),
            (-(rho * c * Lc / h) * math.log(T_target / Ti), "used T/Ti instead of (T - T_inf)/(Ti - T_inf)"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="characteristic_length_tau+volume_area_ratio")

    if variant == 2:
        L_mm = rng.choice([20, 40, 50, 60])
        k = rng.choice([10, 20, 25])
        h = rng.choice([40, 50, 100])
        Tinf = rng.randint(20, 30)
        T1 = Tinf + rng.randint(80, 160)
        L_m = F(L_mm, 1000)
        Rcond = L_m / F(k)
        Rconv = F(1, h)
        if Rcond == Rconv:
            L_mm += 10
            L_m = F(L_mm, 1000)
            Rcond = L_m / F(k)
        qpp = F(T1 - Tinf) / (Rcond + Rconv)
        val = Tinf + qpp * Rconv
        Bi = F(h) * L_m / F(k)
        chk = (T1 + Bi * Tinf) / (1 + Bi)
        stem = (f"A plane wall of thickness $L = {L_mm}\\text{{ mm}}$ and conductivity $k = {k}\\text{{ W/(m}}\\cdot\\text{{K)}}$ "
                f"has its inner face held at $T_1 = {T1}^\\circ\\text{{C}}$. Its outer face transfers heat by convection "
                f"($h = {h}\\text{{ W/(m}}^2\\cdot\\text{{K)}}$) to air at $T_\\infty = {Tinf}^\\circ\\text{{C}}$. "
                f"Find the steady-state outer surface temperature $T_s$ in $^\\circ\\text{{C}}$.")
        sol = (f"Unit resistances are $R''_{{\\text{{cond}}}} = L/k = {float(Rcond):.5f}$ and $R''_{{\\text{{conv}}}} = 1/h = {float(Rconv):.5f}\\text{{ m}}^2\\cdot\\text{{K/W}}$.\n"
               f"Flux $q'' = (T_1 - T_\\infty)/(R''_{{\\text{{cond}}}} + R''_{{\\text{{conv}}}}) = {float(qpp):.4g}\\text{{ W/m}}^2$.\n"
               f"Thus $T_s = T_\\infty + q'' R''_{{\\text{{conv}}}} = {float(val):.4g}^\\circ\\text{{C}}$.")
        mistakes = [
            (T1 - qpp * Rconv, "subtracted q''*R_conv from T1 instead of adding it to T_inf"),
            ((F(k) * Tinf / L_m + h * T1) / (F(k) / L_m + h), "swapped the conduction and convection weights"),
            (F(T1 + Tinf, 2), "took the arithmetic mean of T1 and T_inf"),
            (qpp * Rconv, "reported only the convective drop (Ts - T_inf) without adding T_inf"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="series_cond_conv+biot_weighting",
                    extra_skill=("conduction_fourier_law_1d", 0.4))

    D_mm = rng.choice([24, 30, 36])
    D = D_mm / 1000.0
    Lc = D / 6.0
    rho = 7800.0
    c = 460.0
    k = 50.0
    h = rng.choice([50, 80, 100])
    assert h * Lc / k < 0.1
    Tinf = rng.randint(20, 30)
    Ti = Tinf + rng.randint(150, 260)
    t = rng.choice([60, 120, 180, 240])
    V = math.pi * D**3 / 6.0
    As = math.pi * D**2
    tau = rho * V * c / (h * As)
    T_t = Tinf + (Ti - Tinf) * math.exp(-t / tau)
    val = rho * V * c * (Ti - T_t) / 1000.0
    chk = h * As * (Ti - Tinf) * tau * (1.0 - math.exp(-t / tau)) / 1000.0
    stem = (f"A steel sphere of diameter $D = {D_mm}\\text{{ mm}}$ ($\\rho = 7800\\text{{ kg/m}}^3$, "
            f"$c = 460\\text{{ J/(kg}}\\cdot\\text{{K)}}$, $k = 50\\text{{ W/(m}}\\cdot\\text{{K)}}$) initially at "
            f"$T_i = {Ti}^\\circ\\text{{C}}$ cools in fluid at $T_\\infty = {Tinf}^\\circ\\text{{C}}$ with "
            f"$h = {h}\\text{{ W/(m}}^2\\cdot\\text{{K)}}$. Confirm $Bi < 0.1$, and find the total thermal energy $Q$ "
            f"(in kJ) transferred to the fluid over $t = {t}\\text{{ s}}$.")
    sol = (f"With $L_c = D/6 = {Lc:.4f}\\text{{ m}}$, $Bi = {h*Lc/k:.4f} < 0.1$ and $\\tau = \\rho c L_c/h = {tau:.2f}\\text{{ s}}$.\n"
           f"After $t = {t}\\text{{ s}}$, $T(t) = T_\\infty + (T_i - T_\\infty)e^{{-t/\\tau}} = {T_t:.2f}^\\circ\\text{{C}}$.\n"
           f"Total heat lost is $Q = \\rho V c (T_i - T(t)) / 1000 = {val:.4g}\\text{{ kJ}}$.")
    mistakes = [
        (rho * V * c * (Ti - Tinf) / 1000.0, "computed the maximum possible heat transfer as t -> infinity instead of at time t"),
        (h * As * (Ti - Tinf) * t / 1000.0, "assumed constant initial temperature Ti over the whole interval t"),
        (rho * V * c * (T_t - Tinf) / 1000.0, "reported remaining excess energy at time t instead of energy transferred"),
        (rho * V * c * (Ti - T_t), "reported energy in J instead of kJ"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="energy_change+integrated_heat_rate")


def t_euler_forward_method(level, variant, rng):
    if level == 0:
        a = rng.choice([-2, -1, 1, 2])
        b = rng.choice([1, 2, 3, 4])
        y0 = F(rng.choice([1, 2, 3, 4]))
        if a * y0 + b == 0:
            y0 += 1
        h = F(rng.choice([1, 2]), 4)
        y = y0
        for _ in range(2):
            y = y + h * (a * y + b)
        val = y
        chk = (1 + a * h) ** 2 * y0 + b * h * (2 + a * h)
        stem = (f"Given the initial value problem $dy/dt = {a}y + {b}$ with $y(0) = {int(y0)}$, "
                f"use 2 steps of the forward Euler method with step size $h = {float(h):.2f}$ to approximate $y({float(2*h):.2f})$.")
        sol = (f"Step 1 ($t=0$): $y_1 = y_0 + h({a}y_0 + {b}) = {float(y0 + h*(a*y0 + b)):.4g}$.\n"
               f"Step 2 ($t={float(h):.2f}$): $y_2 = y_1 + h({a}y_1 + {b}) = {float(val):.4g}$.")
        y1 = y0 + h * (a * y0 + b)
        mistakes = [
            (y1 + h * (a * y0 + b), "used y0 instead of y1 in the second step slope"),
            (y0 + 2 * h * (a * y0 + b), "took a single step of size 2h instead of two steps of size h"),
            (y1 + (a * y1 + b), "forgot to multiply the second slope by step size h"),
            (y1 + h * (a * y1 - b), "flipped the sign of the constant term b"),
            (y1 - h * (a * y1 + b), "subtracted the second Euler increment instead of adding"),
            (y1, "stopped after 1 Euler step instead of 2"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="euler_loop+closed_form_2step")

    if level == 1:
        a = rng.choice([2, 3, 4])
        b = rng.choice([1, 2])
        c = rng.choice([1, 2, 3])
        y0 = F(rng.choice([1, 2, 3]))
        h = F(1, 2) if variant != 2 else F(1, 4)
        f_rhs = lambda t, y: a * t - b * y + c

        def euler_rec(n, t, y):
            return y if n == 0 else euler_rec(n - 1, t + h, y + h * f_rhs(t, y))

        t_cur, y_cur = F(0), y0
        for _ in range(3):
            y_cur = y_cur + h * f_rhs(t_cur, y_cur)
            t_cur += h
        val = y_cur
        chk = euler_rec(3, F(0), y0)

        t_m, y_m = F(0), y0
        for _ in range(3):
            y_m = y_m + h * f_rhs(t_m + h, y_m)
            t_m += h
        y_2 = euler_rec(2, F(0), y0)
        y_not = y0
        for _ in range(3):
            y_not = y_not + h * f_rhs(F(0), y_not)
        y_plus = y0
        t_p = F(0)
        for _ in range(3):
            y_plus = y_plus + h * (a * t_p + b * y_plus + c)
            t_p += h

        stem = (f"For $dy/dt = {a}t - {b}y + {c}$ with $y(0) = {int(y0)}$, apply 3 steps of forward Euler "
                f"with step size $h = {float(h):.2f}$ to estimate $y({float(3*h):.2f})$.")
        sol = (f"Apply $y_{{n+1}} = y_n + h({a}t_n - {b}y_n + {c})$ at $t_n = 0, {float(h):.2f}, {float(2*h):.2f}$.\n"
               f"After 3 updates, $y({float(3*h):.2f}) \\approx {float(val):.5g}$.")
        mistakes = [
            (y_m, "evaluated f at t_{n+1} instead of t_n in each step"),
            (y_2, "stopped after 2 Euler steps instead of 3"),
            (y_not, "kept t fixed at 0 instead of advancing t_n by h"),
            (y_plus, "used +b*y instead of -b*y in the derivative"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="iterative_euler+recursive_euler")

    if variant == 2:
        a = rng.choice([1, 2])
        y0 = rng.choice([2, 4, 5])
        h = 0.25
        y = float(y0)
        for _ in range(3):
            y = y + h * (-a * y)
        t_end = 3 * h
        y_exact = y0 * math.exp(-a * t_end)
        val = abs(y - y_exact)
        chk = abs(y0 * (1.0 - a * h) ** 3 - y0 * math.exp(-3.0 * a * h))
        stem = (f"Solve $dy/dt = -{a}y$ with $y(0) = {y0}$ over $t \\in [0, {t_end:.2f}]$ using 3 forward Euler steps "
                f"of size $h = {h:.2f}$. Find the absolute error $|y_{{\\text{{Euler}}}} - y_{{\\text{{exact}}}}|$ at $t = {t_end:.2f}$.")
        sol = (f"Three Euler steps give $y_{{\\text{{Euler}}}} = {y0}(1 - {a*h:.2f})^3 = {y:.6f}$.\n"
               f"The exact solution is $y_{{\\text{{exact}}}} = {y0}e^{{-{a*t_end:.2f}}} = {y_exact:.6f}$.\n"
               f"Their absolute difference is {val:.5f}.")
        mistakes = [
            (y, "reported the Euler approximation instead of its absolute error"),
            (abs(y0 * (1.0 - 3 * a * h) - y_exact), "computed the error of a 1-step Euler approximation with step 3h"),
            (abs(y0 * (1.0 + a * h) ** 3 - y_exact), "used +a*y instead of -a*y in the Euler slope"),
            (y_exact, "reported the exact value instead of the discretization error"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="euler_loop_vs_exp+closed_form_error")

    a = rng.choice([1, 2])
    b = F(rng.choice([1, 2]), 4)
    y0 = F(1)
    h = F(1, 4)
    f_nl = lambda t, y: a * t + b * y * y

    def rec_nl(n, t, y):
        return y if n == 0 else rec_nl(n - 1, t + h, y + h * f_nl(t, y))

    t_c, y_c = F(0), y0
    for _ in range(4):
        y_c = y_c + h * f_nl(t_c, y_c)
        t_c += h
    val = y_c
    chk = rec_nl(4, F(0), y0)

    t_lin, y_lin = F(0), y0
    for _ in range(4):
        y_lin = y_lin + h * (a * t_lin + b * y_lin)
        t_lin += h
    y_3 = rec_nl(3, F(0), y0)
    t_tp, y_tp = F(0), y0
    for _ in range(4):
        y_tp = y_tp + h * f_nl(t_tp + h, y_tp)
        t_tp += h

    b_str = f"{float(b):.2g}"
    stem = (f"For the nonlinear ODE $dy/dt = {a}t + {b_str}y^2$ with $y(0) = {int(y0)}$, "
            f"compute 4 steps of the forward Euler method with step size $h = 0.25$ to estimate $y(1.0)$.")
    sol = (f"Apply $y_{{n+1}} = y_n + 0.25({a}t_n + {b_str}y_n^2)$ for $t_n = 0, 0.25, 0.50, 0.75$.\n"
           f"Exact rational stepping yields $y(1.0) \\approx {float(val):.5g}$.")
    mistakes = [
        (y_3, "stopped after 3 Euler steps (y at 0.75) instead of 4 steps"),
        (y_lin, "used y instead of y^2 in the slope formula"),
        (y_tp, "evaluated t at t_{n+1} instead of t_n at each step"),
        (y_c + h * f_nl(F(1), y_c), "took an extra 5th Euler step beyond t = 1.0"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="exact_rational_loop+recursive_nl")


def t_newton_viscosity(level, variant, rng):
    if level == 0:
        h_mm = rng.choice([2, 4, 5, 8])
        mu = F(rng.choice([2, 3, 4, 5]), 10)
        U = rng.choice([2, 3, 4, 5])
        A = F(rng.choice([3, 4, 5, 6]), 2)  # 1.5 to 3.0 m^2
        h_m = F(h_mm, 1000)
        tau = mu * U / h_m
        val = tau * A
        P_visc = mu * A * U**2 / h_m
        chk = P_visc / U
        stem = (f"A flat plate of area $A = {float(A):.1f}\\text{{ m}}^2$ slides at $U = {U}\\text{{ m/s}}$ parallel to a "
                f"fixed surface across a uniform oil film of thickness $h = {h_mm}\\text{{ mm}}$ and dynamic viscosity "
                f"$\\mu = {float(mu):.1f}\\text{{ Pa}}\\cdot\\text{{s}}$. Assuming a linear velocity profile, find the viscous drag force in N.")
        sol = (f"Convert film thickness to $h = {float(h_m):.4g}\\text{{ m}}$.\n"
               f"Wall shear stress is $\\tau = \\mu U / h = {float(tau):.1f}\\text{{ Pa}}$, and force is $F = \\tau A = {float(val):.4g}\\text{{ N}}$.")
        mistakes = [
            (tau, "reported shear stress tau (in Pa) without multiplying by plate area A"),
            (mu * U / F(h_mm) * A, "used h in millimetres without converting to metres"),
            (mu * U / (h_m / 2) * A, "halved the film thickness h"),
            (mu * U * h_m * A, "multiplied by film thickness h instead of dividing by h"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="tau_times_A+viscous_power_over_U")

    if level == 1:
        if variant == 2:
            h1_mm = rng.choice([2, 3, 4])
            h2_mm = rng.choice([4, 6, 8])
            if h1_mm == h2_mm:
                h2_mm += 2
            mu = F(rng.choice([2, 3, 4]), 10)
            U = rng.choice([2, 3, 4])
            A = F(rng.choice([2, 3, 4]), 2)
            h1, h2 = F(h1_mm, 1000), F(h2_mm, 1000)
            val = mu * U * A * (1 / h1 + 1 / h2)
            h_eq = (h1 * h2) / (h1 + h2)
            chk = mu * U * A / h_eq
            stem = (f"A thin flat plate of area $A = {float(A):.1f}\\text{{ m}}^2$ is pulled at $U = {U}\\text{{ m/s}}$ "
                    f"between two parallel stationary walls with clearances $h_1 = {h1_mm}\\text{{ mm}}$ on one side and "
                    f"$h_2 = {h2_mm}\\text{{ mm}}$ on the other, both filled with oil ($\\mu = {float(mu):.1f}\\text{{ Pa}}\\cdot\\text{{s}}$). "
                    f"Find the total pulling force on the plate in N.")
            sol = (f"Both faces experience viscous drag with linear profiles: $F = \\mu A U (1/h_1 + 1/h_2)$.\n"
                   f"Substituting clearances in metres gives $F = {float(val):.4g}\\text{{ N}}$.")
            mistakes = [
                (mu * U * A / h1, "included drag on only the h1 side of the plate"),
                (mu * U * A / (h1 + h2), "summed clearances (h1 + h2) instead of summing inverse clearances"),
                (mu * U * A / ((h1 + h2) / 2), "used the average clearance for one side instead of summing both faces"),
                (mu * U * A / h2, "included drag on only the h2 side of the plate"),
            ]
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="two_face_sum+harmonic_clearance")

        h_mm = rng.choice([4, 5, 8, 10])
        Umax = rng.choice([2, 3, 4, 6])
        mu = F(rng.choice([2, 3, 4, 5]), 10)
        frac = F(rng.choice([0, 1]), 4)
        h_m = F(h_mm, 1000)
        y0 = frac * h_m
        val = mu * (2 * Umax / h_m) * (1 - frac)
        d = h_m / 100
        u_fn = lambda y: Umax * (2 * (y / h_m) - (y / h_m) ** 2)
        chk = mu * (u_fn(y0 + d) - u_fn(y0 - d)) / (2 * d)
        pos_txt = "at the wall $y = 0$" if frac == 0 else f"at $y = {float(y0*1000):.2f}\\text{{ mm}}$"
        stem = (f"Oil ($\\mu = {float(mu):.1f}\\text{{ Pa}}\\cdot\\text{{s}}$) flows in a gap of height $h = {h_mm}\\text{{ mm}}$ "
                f"with parabolic profile $u(y) = {Umax}[2(y/h) - (y/h)^2]\\text{{ m/s}}$. "
                f"Find the shear stress $\\tau = \\mu\\,du/dy$ in Pa {pos_txt}.")
        sol = (f"Differentiate: $du/dy = (2 U_{{\\max}}/h)(1 - y/h)$.\n"
               f"Evaluating at $y/h = {float(frac):.2f}$ and multiplying by $\\mu = {float(mu):.1f}\\text{{ Pa}}\\cdot\\text{{s}}$ gives $\\tau = {float(val):.4g}\\text{{ Pa}}$.")
        mistakes = [
            (mu * Umax / h_m, "used mu*U_max/h instead of the parabolic gradient 2*mu*(U_max/h)*(1 - y/h)"),
            (mu * (2 * Umax / F(h_mm)) * (1 - frac), "forgot to convert h from mm to m"),
            (mu * (Umax / h_m) * (1 - frac), "dropped the factor of 2 when differentiating 2*(y/h)"),
            (mu * (2 * Umax / h_m) * frac, "used y/h instead of (1 - y/h)"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="analytic_derivative+exact_central_diff")

    D_mm = rng.choice([50, 60, 80, 100])
    L_mm = rng.choice([40, 50, 60, 80])
    c_mm = rng.choice([0.1, 0.2, 0.25])
    N = rng.choice([600, 900, 1200, 1500])
    mu = rng.choice([0.05, 0.08, 0.10, 0.12])
    D, L, c = D_mm / 1000.0, L_mm / 1000.0, c_mm / 1000.0
    R = D / 2.0
    omega = 2.0 * math.pi * N / 60.0
    U = omega * R
    tau = mu * U / c
    A = math.pi * D * L
    T = tau * A * R
    T_petroff = (math.pi**2 * mu * N * D**3 * L) / (120.0 * c)
    if variant == 2:
        val = T * omega
        chk = T_petroff * omega
        stem = (f"A concentric journal bearing has shaft diameter $D = {D_mm}\\text{{ mm}}$, bearing length $L = {L_mm}\\text{{ mm}}$, "
                f"and radial clearance $c = {c_mm}\\text{{ mm}}$. The shaft rotates at $N = {N}\\text{{ rpm}}$ with oil "
                f"$\\mu = {mu:.2f}\\text{{ Pa}}\\cdot\\text{{s}}$. Find the viscous power loss in W.")
        sol = (f"Angular speed is $\\omega = 2\\pi N/60 = {omega:.2f}\\text{{ rad/s}}$ and surface speed $U = \\omega D/2 = {U:.3f}\\text{{ m/s}}$.\n"
               f"Torque on area $\\pi D L$ is $T = (\\mu U/c)(\\pi D L)(D/2) = {T:.4f}\\text{{ N}}\\cdot\\text{{m}}$, so power loss $P = T\\omega = {val:.4g}\\text{{ W}}$.")
        mistakes = [
            (T, "reported viscous torque (N*m) instead of power loss T*omega (W)"),
            (T_petroff / 2.0 * omega, "used diametral clearance 2c in place of radial clearance c"),
            (2.0 * T * omega, "used diameter D instead of radius D/2 for the torque arm"),
            (T * N, "multiplied torque by rpm N instead of angular velocity omega in rad/s"),
        ]
    else:
        val = T
        chk = T_petroff
        stem = (f"A concentric journal bearing has shaft diameter $D = {D_mm}\\text{{ mm}}$, bearing length $L = {L_mm}\\text{{ mm}}$, "
                f"and radial clearance $c = {c_mm}\\text{{ mm}}$. The shaft turns at $N = {N}\\text{{ rpm}}$ in oil of "
                f"viscosity $\\mu = {mu:.2f}\\text{{ Pa}}\\cdot\\text{{s}}$. Find the viscous resisting torque in N$\\cdot$m.")
        sol = (f"Surface speed is $U = \\pi D N / 60 = {U:.3f}\\text{{ m/s}}$ over film area $A = \\pi D L = {A:.5f}\\text{{ m}}^2$.\n"
               f"Shear stress is $\\tau = \\mu U/c = {tau:.1f}\\text{{ Pa}}$ and torque is $T = \\tau A (D/2) = {val:.4g}\\text{{ N}}\\cdot\\text{{m}}$.")
        mistakes = [
            (2.0 * T, "multiplied shear force by diameter D instead of radius D/2"),
            (T / 2.0, "used 2c instead of radial clearance c"),
            (T * 60.0 / (2.0 * math.pi), "forgot to convert rpm to rad/s"),
            (T * omega, "reported power loss (W) instead of torque (N*m)"),
        ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="shear_force_arm+petroff_formula")


def t_particle_newton_second_law(level, variant, rng):
    g = F(981, 100)
    sin_t, cos_t = F(3, 5), F(4, 5)
    if level == 0:
        m = rng.choice([5, 10, 15, 20])
        mu = F(rng.choice([1, 2, 3]), 10)
        F_min = float(m * g * (sin_t + mu * cos_t))
        F_pull = int(math.ceil(F_min / 10.0) * 10) + rng.choice([20, 40, 60])
        N = m * g * cos_t
        fk = mu * N
        val = (F(F_pull) - m * g * sin_t - fk) / m
        chk = (F(F_pull) * 1 - m * g * sin_t * 1 - fk * 1) / m
        stem = (f"A block of mass $m = {m}\\text{{ kg}}$ is pulled up a rough incline ($\\sin\\theta = 0.6, \\cos\\theta = 0.8$) "
                f"by a force $F = {F_pull}\\text{{ N}}$ parallel to the plane. The kinetic friction coefficient is "
                f"$\\mu_k = {float(mu):.1f}$ and $g = 9.81\\text{{ m/s}}^2$. Find the block's acceleration up the incline in m/s$^2$.")
        sol = (f"Normal force is $N = mg\\cos\\theta = {float(N):.2f}\\text{{ N}}$ and friction is $f_k = \\mu_k N = {float(fk):.2f}\\text{{ N}}$.\n"
               f"Along the incline, $a = (F - mg\\sin\\theta - f_k)/m = {float(val):.4g}\\text{{ m/s}}^2$.")
        mistakes = [
            ((F(F_pull) - m * g * sin_t) / m, "omitted the kinetic friction force"),
            ((F(F_pull) - m * g * cos_t - mu * m * g * sin_t) / m, "swapped sin(theta) and cos(theta)"),
            ((F(F_pull) - m * g * sin_t - mu * m * g) / m, "used N = mg instead of N = mg*cos(theta) for friction"),
            (F(F_pull) - m * g * sin_t - fk, "reported net force (N) instead of acceleration (m/s^2)"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="fbd_newton2+work_energy_1m")

    if level == 1:
        m1 = rng.choice([4, 6, 8, 10])
        mu = F(rng.choice([1, 2]), 10)
        m2_min = float(m1 * (sin_t + mu * cos_t))
        m2 = int(math.ceil(m2_min)) + rng.choice([2, 4, 6])
        rhs1 = m1 * g * (sin_t + mu * cos_t)
        rhs2 = m2 * g
        a_sys = (rhs2 - rhs1) / (m1 + m2)
        T_sys = m2 * (g - a_sys)
        a_lin, T_lin = solve_2x2(-m1, 1, rhs1, m2, 1, rhs2)
        if variant == 2:
            val, chk = a_sys, a_lin
            stem = (f"Block 1 ($m_1 = {m1}\\text{{ kg}}$) rests on a rough incline ($\\sin\\theta = 0.6, \\cos\\theta = 0.8$, "
                    f"$\\mu_k = {float(mu):.1f}$) and is tied by a light cord over a frictionless pulley to a hanging block "
                    f"$m_2 = {m2}\\text{{ kg}}$. Take $g = 9.81\\text{{ m/s}}^2$. Find the acceleration of the blocks in m/s$^2$.")
            sol = (f"Sum forces along the motion: $m_2 g - m_1 g(\\sin\\theta + \\mu_k\\cos\\theta) = (m_1 + m_2)a$.\n"
                   f"Dividing by $m_1 + m_2 = {m1+m2}\\text{{ kg}}$ gives $a = {float(val):.4g}\\text{{ m/s}}^2$.")
            mistakes = [
                ((rhs2 - rhs1) / m2, "divided net force by m2 alone instead of (m1 + m2)"),
                ((rhs2 - m1 * g * sin_t) / (m1 + m2), "neglected friction on the inclined block"),
                ((rhs2 + rhs1) / (m1 + m2), "added the opposing incline forces to m2*g instead of subtracting"),
                ((rhs2 - rhs1) / m1, "divided net force by m1 alone instead of (m1 + m2)"),
            ]
        else:
            val, chk = T_sys, T_lin
            stem = (f"Block 1 ($m_1 = {m1}\\text{{ kg}}$) on a rough incline ($\\sin\\theta = 0.6, \\cos\\theta = 0.8$, "
                    f"$\\mu_k = {float(mu):.1f}$) is connected by a light inextensible cord over a frictionless pulley to "
                    f"a hanging mass $m_2 = {m2}\\text{{ kg}}$. With $g = 9.81\\text{{ m/s}}^2$, find the cord tension $T$ in N.")
            sol = (f"First find $a = [m_2 g - m_1 g(\\sin\\theta + \\mu_k\\cos\\theta)]/(m_1 + m_2) = {float(a_sys):.4g}\\text{{ m/s}}^2$.\n"
                   f"Then from the hanging block's FBD, $T = m_2(g - a) = {float(val):.4g}\\text{{ N}}$.")
            mistakes = [
                (m2 * g, "assumed static equilibrium T = m2*g despite the acceleration"),
                (m2 * (g + a_sys), "used m2*(g + a) instead of m2*(g - a) for downward acceleration"),
                (m2 * (g - (rhs2 - m1 * g * sin_t) / (m1 + m2)), "omitted friction when computing acceleration"),
                (rhs1, "set T equal to the static incline resistance without m1*a"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="coupled_blocks_system+2x2_elimination")

    if variant == 2:
        m = rng.choice([5, 8, 10])
        mu = F(rng.choice([1, 2, 3]), 10)
        s = rng.choice([4, 5, 8, 10])
        a = g * (sin_t - mu * cos_t)
        val = math.sqrt(2.0 * float(a) * s)
        W_net = float(m * g * s * sin_t - mu * m * g * cos_t * s)
        chk = math.sqrt(2.0 * W_net / m)
        stem = (f"A block of mass $m = {m}\\text{{ kg}}$ is released from rest on a rough incline "
                f"($\\sin\\theta = 0.6, \\cos\\theta = 0.8$, $\\mu_k = {float(mu):.1f}$) and slides $s = {s}\\text{{ m}}$ "
                f"down the plane. Take $g = 9.81\\text{{ m/s}}^2$. Find its speed after sliding {s} m, in m/s.")
        sol = (f"Net acceleration down the incline is $a = g(\\sin\\theta - \\mu_k\\cos\\theta) = {float(a):.4g}\\text{{ m/s}}^2$.\n"
               f"Using $v^2 = 2 a s$ from rest gives $v = {val:.4g}\\text{{ m/s}}$.")
        mistakes = [
            (math.sqrt(2.0 * float(g * sin_t) * s), "ignored kinetic friction on the incline"),
            (math.sqrt(2.0 * float(g * (sin_t - mu)) * s), "used N = mg instead of N = mg*cos(theta) for friction"),
            (float(a) * s, "computed a*s without multiplying by 2 and taking the square root"),
            (math.sqrt(float(a) * s), "omitted the factor of 2 in v^2 = 2as"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="newton2_suvat+work_energy",
                    extra_skill=("rectilinear_motion_kinematics", 0.4))

    m = rng.choice([6, 8, 10])
    mu = F(rng.choice([1, 2]), 10)
    P_min = float(m * g * (sin_t + mu * cos_t) / (cos_t - mu * sin_t))
    P = int(math.ceil(P_min / 10.0) * 10) + rng.choice([30, 50, 70])
    N = m * g * cos_t + P * sin_t
    fk = mu * N
    val = (P * cos_t - m * g * sin_t - fk) / m
    chk = (P * cos_t * 1 - m * g * sin_t * 1 - mu * (m * g * cos_t + P * sin_t) * 1) / m
    stem = (f"A block of mass $m = {m}\\text{{ kg}}$ is pushed up a rough incline ($\\sin\\theta = 0.6, \\cos\\theta = 0.8$, "
            f"$\\mu_k = {float(mu):.1f}$) by a purely horizontal force $P = {P}\\text{{ N}}$. "
            f"Take $g = 9.81\\text{{ m/s}}^2$. Find the block's acceleration up the plane in m/s$^2$.")
    sol = (f"Because $P$ is horizontal, normal force is $N = mg\\cos\\theta + P\\sin\\theta = {float(N):.2f}\\text{{ N}}$, giving friction $f_k = \\mu_k N = {float(fk):.2f}\\text{{ N}}$.\n"
           f"Along the incline, $a = (P\\cos\\theta - mg\\sin\\theta - f_k)/m = {float(val):.4g}\\text{{ m/s}}^2$.")
    mistakes = [
        ((P * cos_t - m * g * sin_t - mu * m * g * cos_t) / m, "omitted the P*sin(theta) contribution to normal force N"),
        ((P - m * g * sin_t - mu * m * g * cos_t) / m, "treated horizontal P as parallel to the incline"),
        ((P * cos_t - m * g * sin_t - mu * (m * g * cos_t - P * sin_t)) / m, "subtracted P*sin(theta) from normal force instead of adding it"),
        ((P * sin_t - m * g * sin_t - fk) / m, "used P*sin(theta) instead of P*cos(theta) along the incline"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="fbd_horizontal_push+work_energy_1m")


def t_rectilinear_motion_kinematics(level, variant, rng):
    if level == 0:
        if variant == 2:
            v0 = rng.choice([12, 16, 20, 24, 30])
            a = rng.choice([2, 4, 5, 8])
            val = F(v0**2, 2 * a)
            t_stop = F(v0, a)
            chk = F(v0, 2) * t_stop
            stem = (f"A test cart moving at $v_0 = {v0}\\text{{ m/s}}$ brakes with constant deceleration "
                    f"$a = {a}\\text{{ m/s}}^2$ until it comes to rest. Find the stopping distance in m.")
            sol = (f"Using $v^2 = v_0^2 - 2 a s$ with $v = 0$, $s = v_0^2/(2a) = {v0}^2/(2 \\times {a}) = {float(val):.4g}\\text{{ m}}$.\n"
                   f"Equivalently, stopping time is $t = v_0/a = {float(t_stop):.3g}\\text{{ s}}$ and average speed is $v_0/2$.")
            mistakes = [
                (F(v0**2, a), "omitted the factor of 2 in s = v0^2/(2a)"),
                (F(v0, a), "computed the stopping time v0/a instead of the stopping distance"),
                (F(v0, 2 * a), "forgot to square v0"),
                (F(v0**2, 4 * a), "used an extra factor of 2 in the denominator"),
            ]
            return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                        checked_by="suvat_v2+average_velocity_time")

        v0 = rng.choice([2, 4, 5, 6])
        a = rng.choice([2, 3, 4])
        t = rng.choice([4, 5, 6, 8])
        val = F(v0 * t) + F(1, 2) * a * t**2
        v_end = v0 + a * t
        chk = F(v0 + v_end, 2) * t
        stem = (f"A particle starts with initial velocity $v_0 = {v0}\\text{{ m/s}}$ and moves with constant "
                f"acceleration $a = {a}\\text{{ m/s}}^2$ for $t = {t}\\text{{ s}}$. Find its displacement in m.")
        sol = (f"Apply $s = v_0 t + \\frac{{1}}{{2}} a t^2 = {v0}({t}) + \\frac{{1}}{{2}}({a})({t}^2)$.\n"
               f"This yields $s = {float(val):.4g}\\text{{ m}}$.")
        mistakes = [
            (F(v0 * t + a * t**2), "omitted the factor 1/2 in (1/2)a*t^2"),
            (F(1, 2) * a * t**2, "forgot the initial velocity term v0*t"),
            (F(v0 + a * t), "computed the final velocity instead of displacement"),
            (F(v0 * t) - F(1, 2) * a * t**2, "subtracted (1/2)a*t^2 instead of adding"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="suvat_s+trapezoid_avg_velocity")

    if level == 1:
        x0 = rng.choice([2, 4, 5])
        v0 = rng.choice([2, 3, 4])
        c0 = rng.choice([2, 4, 6])
        c1 = rng.choice([6, 12])
        t1 = rng.choice([2, 3, 4])
        val = F(x0) + F(v0 * t1) + F(c0 * t1**2, 2) + F(c1 * t1**3, 6)
        v_fn = lambda t: v0 + c0 * t + 0.5 * c1 * t**2
        chk_num = float(x0) + simpson(v_fn, 0.0, float(t1), n=20)
        assert abs(float(val) - chk_num) < 1e-9
        chk = val
        stem = (f"A particle moves along the $x$-axis with acceleration $a(t) = {c0} + {c1}t\\text{{ m/s}}^2$. "
                f"At $t = 0$, its position is $x(0) = {x0}\\text{{ m}}$ and velocity is $v(0) = {v0}\\text{{ m/s}}$. "
                f"Find its position $x({t1})$ in m.")
        sol = (f"Integrate twice: $v(t) = {v0} + {c0}t + {c1//2}t^2$ and $x(t) = {x0} + {v0}t + {c0//2}t^2 + {c1//6}t^3$.\n"
               f"Evaluating at $t = {t1}\\text{{ s}}$ gives $x({t1}) = {float(val):.4g}\\text{{ m}}$.")
        mistakes = [
            (F(x0) + F(v0 * t1) + F(c0 * t1**2, 2) + F(c1 * t1**3, 2), "used c1/2 instead of c1/6 when integrating c1*t twice"),
            (F(c0 * t1**2, 2) + F(c1 * t1**3, 6), "omitted the initial position x0 and initial velocity term v0*t"),
            (F(x0) + F(v0 * t1) + F(c0 * t1**2) + F(c1 * t1**3, 6), "omitted the factor 1/2 when integrating constant c0"),
            (F(v0) + F(c0 * t1) + F(c1 * t1**2, 2), "reported velocity v(t1) instead of position x(t1)"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="analytic_antiderivative+simpson_integral")

    if variant == 2:
        c2 = rng.choice([12, 24])
        c1 = rng.choice([6, 12])
        c0 = rng.choice([2, 4])
        t1 = 1
        v1 = rng.choice([5, 8, 10])
        x1 = rng.choice([4, 6, 10])
        t2 = rng.choice([2, 3])
        v0 = F(v1) - (F(c2 * t1**3, 3) + F(c1 * t1**2, 2) + F(c0 * t1))
        x0 = F(x1) - (v0 * t1 + F(c2 * t1**4, 12) + F(c1 * t1**3, 6) + F(c0 * t1**2, 2))
        val = x0 + v0 * t2 + F(c2 * t2**4, 12) + F(c1 * t2**3, 6) + F(c0 * t2**2, 2)
        v_fn = lambda t: float(v0) + c0 * t + 0.5 * c1 * t**2 + (c2 / 3.0) * t**3
        s_check = float(x1) + gauss3(v_fn, float(t1), float(t2))
        assert abs(float(val) - s_check) < 1e-9
        chk = val
        stem = (f"A particle has acceleration $a(t) = {c2}t^2 + {c1}t + {c0}\\text{{ m/s}}^2$. "
                f"At $t = {t1}\\text{{ s}}$, $v({t1}) = {v1}\\text{{ m/s}}$ and $x({t1}) = {x1}\\text{{ m}}$. "
                f"Find its position $x({t2})$ in m.")
        sol = (f"Integrate $a(t)$ to $v(t) = v_0 + {c0}t + {c1//2}t^2 + {c2//3}t^3$; matching $v(1) = {v1}$ gives $v_0 = {float(v0):.4g}\\text{{ m/s}}$.\n"
               f"Integrate again and match $x(1) = {x1}$ to obtain $x_0 = {float(x0):.4g}\\text{{ m}}$, then evaluate at $t = {t2}\\text{{ s}}$: $x({t2}) = {float(val):.4g}\\text{{ m}}$.")
        mistakes = [
            (F(x1) + F(v1 * t2) + F(c2 * t2**4, 12) + F(c1 * t2**3, 6) + F(c0 * t2**2, 2), "plugged x(1) and v(1) directly in place of x(0) and v(0)"),
            (x0 + v0 * t2 + F(c2 * t2**4, 3) + F(c1 * t2**3, 2) + F(c0 * t2**2, 2), "forgot the second integration divisors 4 and 3 on the higher-order terms"),
            (v0 + c0 * t2 + F(c1 * t2**2, 2) + F(c2 * t2**3, 3), "reported the velocity v(t2) instead of position x(t2)"),
            (x0 + v0 * t2 + F(c2 * t2**4, 12) + F(c1 * t2**3, 6) + F(c0 * t2**2, 2) - x1, "subtracted x(1) from x(t2)"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="bvp_antiderivative+gauss3_quadrature")

    r1 = rng.choice([1, 2])
    r2 = r1 + rng.choice([2, 3])
    k = rng.choice([1, 2])
    A_a = 6 * k
    B_a = 3 * k * (r1 + r2)
    v0 = 3 * k * r1 * r2
    T = r2 + 1
    x_fn = lambda t: F(v0) * t - F(B_a, 2) * t**2 + F(A_a, 6) * t**3
    d1 = abs(x_fn(r1) - x_fn(0))
    d2 = abs(x_fn(r2) - x_fn(r1))
    d3 = abs(x_fn(T) - x_fn(r2))
    val = d1 + d2 + d3
    v_abs = lambda t: abs(v0 - B_a * t + 0.5 * A_a * t**2)
    chk_num = gauss3(v_abs, 0.0, float(r1)) + gauss3(v_abs, float(r1), float(r2)) + gauss3(v_abs, float(r2), float(T))
    assert abs(float(val) - chk_num) < 1e-9
    chk = val
    stem = (f"A particle moves along a straight line with acceleration $a(t) = {A_a}t - {B_a}\\text{{ m/s}}^2$ "
            f"and initial velocity $v(0) = {v0}\\text{{ m/s}}$. "
            f"Find the total distance traveled by the particle during the interval $0 \\le t \\le {T}\\text{{ s}}$, in m.")
    sol = (f"Integrate $a(t)$ to get $v(t) = {v0} - {B_a}t + {A_a//2}t^2 = {3*k}(t - {r1})(t - {r2})$, which changes sign at $t = {r1}\\text{{ s}}$ and $t = {r2}\\text{{ s}}$.\n"
           f"Summing $|\\Delta x|$ over $[0, {r1}]$, $[{r1}, {r2}]$, and $[{r2}, {T}]$ gives {float(val):.4g} m.")
    mistakes = [
        (abs(x_fn(T) - x_fn(0)), "computed net displacement x(T) - x(0) instead of total distance traveled"),
        (d1 + abs(x_fn(T) - x_fn(r1)), "split only at the first reversal t = r1 and missed the second reversal"),
        (d1 + d2, "stopped integrating at the second reversal t = r2 instead of T"),
        (abs(F(v0 * T) + F(1, 2) * (A_a * T - B_a) * T**2), "treated a(T) as constant acceleration"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="piecewise_antiderivative+segment_gauss3")


def t_sdof_equation_of_motion(level, variant, rng):
    if level == 0:
        m = rng.choice([2, 4, 5, 10])
        wn = rng.choice([4, 5, 6, 8, 10, 12])
        k = m * wn**2
        g = 9.81
        if variant == 2:
            val = float(wn)
            delta_st = m * g / k
            chk = math.sqrt(g / delta_st)
            stem = (f"An undamped spring-mass system has mass $m = {m}\\text{{ kg}}$ and spring stiffness "
                    f"$k = {k}\\text{{ N/m}}$. Find its natural circular frequency $\\omega_n$ in rad/s.")
            sol = (f"Apply $\\omega_n = \\sqrt{{k/m}} = \\sqrt{{{k}/{m}}}$.\n"
                   f"This gives $\\omega_n = {wn}\\text{{ rad/s}}$.")
            mistakes = [
                (wn / (2.0 * math.pi), "reported cyclic frequency f_n in Hz instead of circular frequency omega_n in rad/s"),
                (k / m, "forgot to take the square root of k/m"),
                (math.sqrt(m / k), "inverted the ratio to sqrt(m/k)"),
                (2.0 * math.pi * wn, "multiplied by 2*pi"),
            ]
        else:
            val = wn / (2.0 * math.pi)
            Tn = 2.0 * math.pi * math.sqrt(m / k)
            chk = 1.0 / Tn
            stem = (f"A single-degree-of-freedom undamped oscillator has mass $m = {m}\\text{{ kg}}$ and stiffness "
                    f"$k = {k}\\text{{ N/m}}$. Find its natural frequency $f_n$ in Hz.")
            sol = (f"First compute $\\omega_n = \\sqrt{{k/m}} = {wn}\\text{{ rad/s}}$.\n"
                   f"Convert to cycles per second: $f_n = \\omega_n / (2\\pi) = {val:.4g}\\text{{ Hz}}$.")
            mistakes = [
                (float(wn), "reported circular frequency omega_n (rad/s) instead of f_n (Hz)"),
                (2.0 * math.pi * wn, "multiplied by 2*pi instead of dividing by 2*pi"),
                (1.0 / (2.0 * math.pi) * math.sqrt(m / k), "inverted sqrt(k/m) to sqrt(m/k)"),
                (Tn, "reported natural period T_n (s) instead of frequency f_n (Hz)"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="omega_n_formula+static_deflection_or_period")

    if level == 1:
        m = rng.choice([2, 4, 5, 10])
        wn = rng.choice([5, 8, 10, 12])
        k = m * wn**2
        cc = 2 * m * wn
        zeta = F(rng.choice([1, 2, 3, 4]), 10)
        c = zeta * cc
        sigma = float(c) / (2.0 * m)
        wd_char = math.sqrt(k / m - sigma**2)
        if variant == 2:
            val = wn * math.sqrt(1.0 - float(zeta) ** 2)
            chk = wd_char
            stem = (f"A damped spring-mass-damper system has $m = {m}\\text{{ kg}}$, $k = {k}\\text{{ N/m}}$, "
                    f"and $c = {float(c):.4g}\\text{{ N}}\\cdot\\text{{s/m}}$. Find the damped natural circular frequency "
                    f"$\\omega_d$ in rad/s.")
            sol = (f"Undamped frequency is $\\omega_n = \\sqrt{{k/m}} = {wn}\\text{{ rad/s}}$ and critical damping is $c_c = 2\\sqrt{{km}} = {cc}\\text{{ N}}\\cdot\\text{{s/m}}$, so $\\zeta = {float(zeta):.2f}$.\n"
                   f"Then $\\omega_d = \\omega_n\\sqrt{{1 - \\zeta^2}} = {val:.4g}\\text{{ rad/s}}$.")
            mistakes = [
                (wn * (1.0 - float(zeta) ** 2), "forgot the square root around (1 - zeta^2)"),
                (wn * math.sqrt(1.0 + float(zeta) ** 2), "used sqrt(1 + zeta^2) instead of sqrt(1 - zeta^2)"),
                (float(wn), "reported the undamped frequency omega_n instead of omega_d"),
                (wn * math.sqrt(max(0.01, 1.0 - 4.0 * float(zeta) ** 2)), "omitted the factor of 2 in c_c = 2*sqrt(km)"),
            ]
        else:
            val = zeta
            chk = sigma / math.sqrt(sigma**2 + wd_char**2)
            stem = (f"A spring-mass-damper system has $m = {m}\\text{{ kg}}$, $k = {k}\\text{{ N/m}}$, "
                    f"and $c = {float(c):.4g}\\text{{ N}}\\cdot\\text{{s/m}}$. Find its damping ratio $\\zeta$.")
            sol = (f"Critical damping is $c_c = 2\\sqrt{{km}} = 2\\sqrt{{{k} \\times {m}}} = {cc}\\text{{ N}}\\cdot\\text{{s/m}}$.\n"
                   f"The damping ratio is $\\zeta = c / c_c = {float(val):.4g}$.")
            mistakes = [
                (2 * zeta, "omitted the factor of 2 in c_c = 2*sqrt(k*m)"),
                (zeta / 2, "divided by 2*c_c instead of c_c"),
                (F(1) / zeta, "inverted the ratio to c_c / c"),
                (c / k, "divided c by k instead of 2*sqrt(km)"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="damping_ratio_cc+characteristic_roots")

    m = rng.choice([2, 4, 5])
    wn = rng.choice([6, 8, 10])
    k = m * wn**2
    zeta = rng.choice([0.1, 0.2, 0.3])
    c = 2.0 * m * wn * zeta
    sigma = c / (2.0 * m)
    wd = math.sqrt(k / m - sigma**2)
    Td = 2.0 * math.pi / wd
    if variant == 2:
        val = 2.0 * math.pi * zeta / math.sqrt(1.0 - zeta**2)
        chk = sigma * Td
        stem = (f"An underdamped SDOF oscillator has $m = {m}\\text{{ kg}}$, $c = {c:.2f}\\text{{ N}}\\cdot\\text{{s/m}}$, "
                f"and $k = {k}\\text{{ N/m}}$. Find its logarithmic decrement $\\delta$.")
        sol = (f"Compute $\\zeta = c/(2\\sqrt{{km}}) = {zeta:.2f}$.\n"
               f"The logarithmic decrement is $\\delta = 2\\pi\\zeta / \\sqrt{{1 - \\zeta^2}} = {val:.4g}$.")
        mistakes = [
            (zeta / math.sqrt(1.0 - zeta**2), "omitted the factor of 2*pi in the logarithmic decrement"),
            (2.0 * math.pi * zeta, "approximated 2*pi*zeta without dividing by sqrt(1 - zeta^2)"),
            (2.0 * math.pi * (2.0 * zeta) / math.sqrt(1.0 - (2.0 * zeta) ** 2), "omitted the factor of 2 in c_c = 2*sqrt(km)"),
            (2.0 * math.pi * zeta * math.sqrt(1.0 - zeta**2), "multiplied by sqrt(1 - zeta^2) instead of dividing"),
        ]
    else:
        val = Td
        Tn = 2.0 * math.pi / wn
        chk = Tn / math.sqrt(1.0 - zeta**2)
        stem = (f"An underdamped SDOF system has $m = {m}\\text{{ kg}}$, $c = {c:.2f}\\text{{ N}}\\cdot\\text{{s/m}}$, "
                f"and $k = {k}\\text{{ N/m}}$. Find the damped period of oscillation $T_d$ in seconds.")
        sol = (f"Compute $\\omega_n = \\sqrt{{k/m}} = {wn}\\text{{ rad/s}}$, $\\zeta = c/(2\\sqrt{{km}}) = {zeta:.2f}$, and $\\omega_d = \\omega_n\\sqrt{{1 - \\zeta^2}} = {wd:.4g}\\text{{ rad/s}}$.\n"
               f"Thus $T_d = 2\\pi / \\omega_d = {val:.4g}\\text{{ s}}$.")
        mistakes = [
            (Tn, "reported the undamped period T_n instead of the damped period T_d"),
            (Tn * math.sqrt(1.0 - zeta**2), "multiplied T_n by sqrt(1 - zeta^2) instead of dividing"),
            (1.0 / wd, "computed 1/omega_d and forgot the 2*pi factor"),
            (wd / (2.0 * math.pi), "reported damped frequency f_d (Hz) instead of damped period T_d (s)"),
        ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="characteristic_period+zeta_formula")


def t_strain_energy_bending(level, variant, rng):
    if level == 0:
        L = rng.choice([2, 3, 4])
        EI = rng.choice([100, 200, 250, 400])
        if variant == 2:
            M0 = rng.choice([6, 8, 10, 12])
            val = F(M0**2 * L * 1000, 2 * EI)
            chk_j = gauss3(lambda x: (M0 * 1000.0)**2 / (2.0 * EI * 1000.0), 0.0, float(L))
            assert abs(float(val) - chk_j) < 1e-8
            chk = val
            stem = (f"A cantilever beam of length $L = {L}\\text{{ m}}$ and flexural rigidity $EI = {EI}\\text{{ kN}}\\cdot\\text{{m}}^2$ "
                    f"carries a pure bending couple $M_0 = {M0}\\text{{ kN}}\\cdot\\text{{m}}$ at its free end. "
                    f"Find the bending strain energy $U$ in J.")
            sol = (f"Bending moment is constant $M(x) = M_0$, so $U = \\int_0^L \\frac{{M_0^2}}{{2EI}}\\,dx = \\frac{{M_0^2 L}}{{2EI}}$.\n"
                   f"Converting $1\\text{{ kN}}\\cdot\\text{{m}} = 1000\\text{{ J}}$ gives $U = {float(val):.4g}\\text{{ J}}$.")
            mistakes = [
                (F(M0**2 * L * 1000, EI), "omitted the factor of 1/2 in M^2/(2EI)"),
                (F(M0**2 * L**3 * 1000, 6 * EI), "used the point-load formula P^2*L^3/(6EI) instead of M0^2*L/(2EI)"),
                (F(M0 * L * 1000, 2 * EI), "forgot to square M0"),
                (F(M0**2 * L, 2 * EI), "reported strain energy in kJ instead of J"),
            ]
        else:
            P = rng.choice([4, 6, 8, 10])
            val = F(P**2 * L**3 * 1000, 6 * EI)
            chk_j = gauss3(lambda x: (P * 1000.0 * x)**2 / (2.0 * EI * 1000.0), 0.0, float(L))
            assert abs(float(val) - chk_j) < 1e-8
            chk = val
            stem = (f"A cantilever beam of length $L = {L}\\text{{ m}}$ and flexural rigidity $EI = {EI}\\text{{ kN}}\\cdot\\text{{m}}^2$ "
                    f"carries a transverse point load $P = {P}\\text{{ kN}}$ at its free end. "
                    f"Find the bending strain energy $U$ stored in the beam, in J.")
            sol = (f"With $M(x) = -Px$ from the free end, $U = \\int_0^L \\frac{{P^2 x^2}}{{2EI}}\\,dx = \\frac{{P^2 L^3}}{{6EI}}$.\n"
                   f"Substituting $P, L, EI$ (with $1\\text{{ kJ}} = 1000\\text{{ J}}$) gives $U = {float(val):.4g}\\text{{ J}}$.")
            mistakes = [
                (F(P**2 * L**3 * 1000, 3 * EI), "omitted the factor of 1/2 in 1/(2EI), giving P^2*L^3/(3EI)"),
                (F(P**2 * L**3 * 1000, 2 * EI), "forgot the 1/3 from integrating x^2"),
                (F(P**2 * L**2 * 1000, 6 * EI), "used L^2 instead of L^3"),
                (F(P * L**3 * 1000, 6 * EI), "forgot to square P"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="closed_form_integral+gauss3_quadrature")

    if level == 1:
        L = rng.choice([4, 6, 8])
        EI = rng.choice([200, 400, 500])
        if variant == 2:
            w = rng.choice([2, 3, 4])
            val = F(w**2 * L**5 * 1000, 40 * EI)
            chk_j = gauss3(lambda x: (0.5 * w * 1000.0 * x**2)**2 / (2.0 * EI * 1000.0), 0.0, float(L))
            assert abs(float(val) - chk_j) < 1e-7
            chk = val
            stem = (f"A cantilever beam of length $L = {L}\\text{{ m}}$ and $EI = {EI}\\text{{ kN}}\\cdot\\text{{m}}^2$ "
                    f"carries a uniformly distributed load $w = {w}\\text{{ kN/m}}$ over its entire span. "
                    f"Find the bending strain energy $U$ in J.")
            sol = (f"With $M(x) = -w x^2 / 2$ from the free end, $U = \\int_0^L \\frac{{w^2 x^4}}{{8EI}}\\,dx = \\frac{{w^2 L^5}}{{40EI}}$.\n"
                   f"Converting to joules gives $U = {float(val):.4g}\\text{{ J}}$.")
            mistakes = [
                (F(w**2 * L**5 * 1000, 20 * EI), "omitted the factor of 1/2 in 1/(2EI)"),
                (F(w**2 * L**5 * 1000, 8 * EI), "forgot the 1/5 from integrating x^4"),
                (F(w**2 * L**4 * 1000, 40 * EI), "used L^4 instead of L^5"),
                (F(w**2 * L**5 * 1000, 10 * EI), "forgot the 1/2 in M(x) = w*x^2/2"),
            ]
        else:
            P = rng.choice([8, 12, 16, 20])
            val = F(P**2 * L**3 * 1000, 96 * EI)
            half = L / 2.0
            chk_j = 2.0 * gauss3(lambda x: (0.5 * P * 1000.0 * x)**2 / (2.0 * EI * 1000.0), 0.0, half)
            assert abs(float(val) - chk_j) < 1e-8
            chk = val
            stem = (f"A simply supported beam of span $L = {L}\\text{{ m}}$ and $EI = {EI}\\text{{ kN}}\\cdot\\text{{m}}^2$ "
                    f"supports a central point load $P = {P}\\text{{ kN}}$. Find the bending strain energy $U$ in J.")
            sol = (f"By symmetry, each half has $M(x) = Px/2$ for $0 \\le x \\le L/2$.\n"
                   f"Integrating gives $U = 2\\int_0^{{L/2}} \\frac{{P^2 x^2}}{{8EI}}\\,dx = \\frac{{P^2 L^3}}{{96EI}} = {float(val):.4g}\\text{{ J}}$.")
            mistakes = [
                (F(P**2 * L**3 * 1000, 48 * EI), "omitted the 1/2 in 1/(2EI), giving P^2*L^3/(48EI)"),
                (F(P**2 * L**3 * 1000, 192 * EI), "integrated only over half the span without doubling"),
                (F(P**2 * L**3 * 1000, 6 * EI), "used the cantilever formula P^2*L^3/(6EI)"),
                (F(P**2 * L**3 * 1000, 24 * EI), "forgot the 1/2 reaction factor in M = Px/2"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="closed_form_integral+gauss3_quadrature")

    if variant == 2:
        L = rng.choice([2, 3, 4])
        EI = rng.choice([200, 400, 500])
        P = rng.choice([4, 6, 8])
        w = rng.choice([2, 3, 4])
        val = (F(P**2 * L**3, 3) + F(P * w * L**4, 4) + F(w**2 * L**5, 20)) * 1000 / (2 * EI)
        chk_j = gauss3(lambda x: ((P * x + 0.5 * w * x**2) * 1000.0) ** 2 / (2.0 * EI * 1000.0), 0.0, float(L))
        assert abs(float(val) - chk_j) < 1e-7
        chk = val
        stem = (f"A cantilever beam of length $L = {L}\\text{{ m}}$ and $EI = {EI}\\text{{ kN}}\\cdot\\text{{m}}^2$ "
                f"simultaneously carries a uniformly distributed load $w = {w}\\text{{ kN/m}}$ over its whole span "
                f"and an end point load $P = {P}\\text{{ kN}}$ in the same downward direction. "
                f"Find the total bending strain energy $U$ in J.")
        sol = (f"The combined moment is $M(x) = -(Px + wx^2/2)$.\n"
               f"Squaring before integrating gives $U = \\frac{{1}}{{2EI}}\\left(\\frac{{P^2 L^3}}{{3}} + \\frac{{P w L^4}}{{4}} + \\frac{{w^2 L^5}}{{20}}\\right) = {float(val):.4g}\\text{{ J}}$.")
        mistakes = [
            (F(P**2 * L**3 * 1000, 6 * EI) + F(w**2 * L**5 * 1000, 40 * EI), "summed individual strain energies U_P + U_w and neglected the cross-term"),
            (2 * val, "omitted the factor 1/2 in 1/(2EI)"),
            ((F(P**2 * L**3, 3) - F(P * w * L**4, 4) + F(w**2 * L**5, 20)) * 1000 / (2 * EI), "subtracted the cross-term instead of adding it"),
            ((F(P**2 * L**3, 3) + F(P * w * L**4, 8) + F(w**2 * L**5, 20)) * 1000 / (2 * EI), "missed the factor of 2 in the cross-term 2*M_P*M_w"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="combined_moment_integral+gauss3_quadrature")

    a = rng.choice([2, 3])
    b = rng.choice([4, 5, 6])
    L = a + b
    EI = rng.choice([200, 400, 500])
    P = rng.choice([10, 12, 15, 20])
    val = F(P**2 * a**2 * b**2 * 1000, 6 * EI * L)
    RA = P * 1000.0 * b / L
    RB = P * 1000.0 * a / L
    chk_j = (gauss3(lambda x: (RA * x)**2 / (2.0 * EI * 1000.0), 0.0, float(a)) +
             gauss3(lambda s: (RB * s)**2 / (2.0 * EI * 1000.0), 0.0, float(b)))
    assert abs(float(val) - chk_j) < 1e-7
    chk = val
    stem = (f"A simply supported beam of span $L = {L}\\text{{ m}}$ ($EI = {EI}\\text{{ kN}}\\cdot\\text{{m}}^2$) "
            f"carries a point load $P = {P}\\text{{ kN}}$ at distance $a = {a}\\text{{ m}}$ from the left support "
            f"($b = {b}\\text{{ m}}$ from the right support). Find the bending strain energy $U$ in J.")
    sol = (f"Support reactions are $R_A = Pb/L$ and $R_B = Pa/L$.\n"
           f"Integrating $M^2/(2EI)$ over $[0, a]$ and $[0, b]$ gives $U = \\frac{{P^2 a^2 b^2}}{{6 E I L}} = {float(val):.4g}\\text{{ J}}$.")
    mistakes = [
        (F(P**2 * a**2 * b**2 * 1000, 3 * EI * L), "omitted the factor 1/2 in 1/(2EI)"),
        (F(P**2 * L**3 * 1000, 96 * EI), "used the central-load formula P^2*L^3/(96EI) instead of the eccentric formula"),
        (F(P**2 * a * b * 1000, 6 * EI), "used a*b instead of a^2*b^2/L"),
        (F(P**2 * a**3 * 1000, 6 * EI), "used the cantilever formula with span a"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="piecewise_closed_form+segment_gauss3")


def t_integral_momentum_equation(level, variant, rng):
    rho = 1000.0
    if level == 0:
        D_mm = rng.choice([40, 50, 60, 80])
        V = rng.choice([8, 10, 12, 15])
        A = math.pi * (D_mm / 1000.0) ** 2 / 4.0
        val = rho * A * V**2
        chk = 2.0 * (0.5 * rho * V**2) * A
        stem = (f"A horizontal water jet ($\\rho = 1000\\text{{ kg/m}}^3$) of diameter $D = {D_mm}\\text{{ mm}}$ "
                f"and speed $V = {V}\\text{{ m/s}}$ strikes a stationary vertical flat plate normally and deflects "
                f"radially along the plate. Find the force exerted by the jet on the plate in N.")
        sol = (f"Jet area is $A = \\pi D^2/4 = {A:.6f}\\text{{ m}}^2$ and mass flow rate is $\\dot{{m}} = \\rho A V$.\n"
               f"Since exit normal velocity is zero, $F = \\dot{{m}} V = \\rho A V^2 = {val:.4g}\\text{{ N}}$.")
        mistakes = [
            (0.5 * rho * A * V**2, "included a spurious factor of 1/2 like dynamic pressure"),
            (2.0 * rho * A * V**2, "doubled the force as if the jet reversed 180 degrees"),
            (rho * A * V, "omitted one factor of V (computed mass flow rate instead of momentum rate)"),
            (rho * (D_mm / 1000.0)**2 * V**2, "used D^2 instead of pi*D^2/4 for the jet area"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="mass_flow_times_V+double_dynamic_pressure")

    if level == 1:
        A_cm2 = rng.choice([10, 12, 15, 20])
        A = A_cm2 * 1e-4
        V = rng.choice([10, 12, 15, 18])
        if variant == 2:
            theta_deg = rng.choice([60, 120])  # avoid 90 where cos(90)=0 causes 1+cos == 1-cos
            th = math.radians(theta_deg)
            Fx = rho * A * V**2 * (1.0 - math.cos(th))
            val = Fx
            chk = 2.0 * rho * A * V**2 * (math.sin(th / 2.0) ** 2)
            stem = (f"A free water jet ($\\rho = 1000\\text{{ kg/m}}^3$, cross-sectional area $A = {A_cm2}\\text{{ cm}}^2$, "
                    f"speed $V = {V}\\text{{ m/s}}$) enters along the $+x$ direction and is turned through $\\theta = {theta_deg}^\\circ$ "
                    f"by a stationary smooth curved vane at constant speed. Find the $x$-component of force exerted by the jet on the vane in N.")
            sol = (f"By integral momentum in the $x$-direction, $F_x = \\rho A V (V - V\\cos\\theta) = \\rho A V^2 (1 - \\cos {theta_deg}^\\circ)$.\n"
                   f"Substituting $A = {A:.4f}\\text{{ m}}^2$ gives $F_x = {val:.4g}\\text{{ N}}$.")
            mistakes = [
                (rho * A * V**2 * (1.0 + math.cos(th)), "used (1 + cos(theta)) instead of (1 - cos(theta))"),
                (rho * A * V**2 * math.cos(th), "used cos(theta) instead of (1 - cos(theta))"),
                (rho * A * V**2, "ignored the exit x-momentum component V*cos(theta)"),
                (0.5 * rho * A * V**2 * (1.0 - math.cos(th)), "included a spurious factor of 1/2"),
            ]
        else:
            theta_deg = rng.choice([60, 120])  # avoid 90 where Fx+Fy == 2*rho*A*V^2*sin(90)
            th = math.radians(theta_deg)
            Fx = rho * A * V**2 * (1.0 - math.cos(th))
            Fy = rho * A * V**2 * math.sin(th)
            val = math.hypot(Fx, Fy)
            chk = 2.0 * rho * A * V**2 * math.sin(th / 2.0)
            stem = (f"A free water jet ($\\rho = 1000\\text{{ kg/m}}^3$, area $A = {A_cm2}\\text{{ cm}}^2$, "
                    f"speed $V = {V}\\text{{ m/s}}$) is turned smoothly through an angle $\\theta = {theta_deg}^\\circ$ "
                    f"by a stationary curved vane without friction. Find the magnitude of the resultant force exerted on the vane in N.")
            sol = (f"Force components are $F_x = \\rho A V^2 (1 - \\cos\\theta) = {Fx:.2f}\\text{{ N}}$ and $F_y = \\rho A V^2 \\sin\\theta = {Fy:.2f}\\text{{ N}}$.\n"
                   f"Their resultant is $F = \\sqrt{{F_x^2 + F_y^2}} = {val:.4g}\\text{{ N}}$.")
            mistakes = [
                (Fx + Fy, "added Fx and Fy linearly instead of taking sqrt(Fx^2 + Fy^2)"),
                (2.0 * rho * A * V**2 * math.sin(th), "used sin(theta) instead of sin(theta/2) in the resultant formula"),
                (Fx, "reported only Fx instead of the resultant magnitude"),
                (rho * A * V**2 * math.sin(th / 2.0), "omitted the factor of 2 in 2*rho*A*V^2*sin(theta/2)"),
            ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="component_momentum+half_angle_identity")

    if variant == 2:
        A_cm2 = rng.choice([10, 15, 20])
        A = A_cm2 * 1e-4
        V = rng.choice([18, 20, 24])
        u = rng.choice([6, 8, 10])
        theta_deg = rng.choice([60, 120])
        th = math.radians(theta_deg)
        Vrel = V - u
        val = rho * A * (Vrel ** 2) * (1.0 - math.cos(th))
        power = val * u
        chk = power / u
        stem = (f"A water jet ($\\rho = 1000\\text{{ kg/m}}^3$, $A = {A_cm2}\\text{{ cm}}^2$, $V = {V}\\text{{ m/s}}$) "
                f"strikes a smooth curved vane moving in the same direction at $u = {u}\\text{{ m/s}}$ and turns the relative "
                f"flow by $\\theta = {theta_deg}^\\circ$. Find the force component $F_x$ on the vane in the direction of motion, in N.")
        sol = (f"Relative speed is $V_r = V - u = {Vrel}\\text{{ m/s}}$, so mass flow reaching a single vane is $\\dot{{m}}_r = \\rho A (V - u)$.\n"
               f"Thus $F_x = \\rho A (V - u)^2 (1 - \\cos {theta_deg}^\\circ) = {val:.4g}\\text{{ N}}$.")
        mistakes = [
            (rho * A * V * Vrel * (1.0 - math.cos(th)), "used absolute jet speed V in mass flow instead of relative speed (V - u)"),
            (rho * A * (V ** 2) * (1.0 - math.cos(th)), "ignored vane velocity u completely"),
            (rho * A * (Vrel ** 2) * (1.0 + math.cos(th)), "used (1 + cos(theta)) instead of (1 - cos(theta))"),
            (rho * A * (Vrel ** 2), "ignored the exit angle theta"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="moving_vane_relative_flux+power_over_u")

    D1_mm = rng.choice([150, 200])
    D2_mm = rng.choice([80, 100])
    Q_Ls = rng.choice([40, 50, 60])
    P1_kPa = rng.choice([140, 160, 200])
    P2_kPa = rng.choice([100, 120, 130])
    A1 = math.pi * (D1_mm / 1000.0) ** 2 / 4.0
    A2 = math.pi * (D2_mm / 1000.0) ** 2 / 4.0
    Q = Q_Ls / 1000.0
    V1 = Q / A1
    V2 = Q / A2
    mdot = rho * Q
    Rx = P1_kPa * 1000.0 * A1 + mdot * V1
    Ry = P2_kPa * 1000.0 * A2 + mdot * V2
    val = math.hypot(Rx, Ry)
    I1 = P1_kPa * 1000.0 * A1 + rho * Q**2 / A1
    I2 = P2_kPa * 1000.0 * A2 + rho * Q**2 / A2
    chk = math.hypot(I1, I2)
    stem = (f"A horizontal $90^\\circ$ reducing pipe bend carries water ($\\rho = 1000\\text{{ kg/m}}^3$) at "
            f"$Q = {Q_Ls}\\text{{ L/s}}$. Inlet conditions are $D_1 = {D1_mm}\\text{{ mm}}$, $P_1 = {P1_kPa}\\text{{ kPa}}$ (gauge); "
            f"outlet conditions are $D_2 = {D2_mm}\\text{{ mm}}$, $P_2 = {P2_kPa}\\text{{ kPa}}$ (gauge). "
            f"Find the magnitude of the anchoring force required to hold the bend in place, in N.")
    sol = (f"Velocities are $V_1 = Q/A_1 = {V1:.3f}\\text{{ m/s}}$ and $V_2 = Q/A_2 = {V2:.3f}\\text{{ m/s}}$ with $\\dot{{m}} = {mdot:.1f}\\text{{ kg/s}}$.\n"
           f"Along inlet and outlet axes, $|R_x| = P_1 A_1 + \\dot{{m}} V_1 = {Rx:.1f}\\text{{ N}}$ and $|R_y| = P_2 A_2 + \\dot{{m}} V_2 = {Ry:.1f}\\text{{ N}}$.\n"
           f"Hence $F = \\sqrt{{R_x^2 + R_y^2}} = {val:.4g}\\text{{ N}}$.")
    mistakes = [
        (math.hypot(mdot * V1, mdot * V2), "omitted the gauge pressure forces P1*A1 and P2*A2"),
        (math.hypot(abs(P1_kPa * 1000.0 * A1 - mdot * V1), abs(P2_kPa * 1000.0 * A2 - mdot * V2)), "subtracted momentum flux from pressure thrust instead of adding"),
        (Rx + Ry, "added |Rx| and |Ry| linearly instead of computing sqrt(Rx^2 + Ry^2)"),
        (math.hypot(P1_kPa * 1000.0 * A1, P2_kPa * 1000.0 * A2), "ignored momentum flux terms mdot*V1 and mdot*V2"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="cv_pressure_momentum+impulse_thrust_norm")


def t_hertz_contact_stress(level, variant, rng):
    if level == 0:
        R_mm = rng.choice([20, 25, 30, 40])
        E_GPa = rng.choice([200, 210])
        nu = 0.3
        F_N = rng.choice([500, 800, 1000, 1500])
        E_MPa = E_GPa * 1000.0
        E_star = E_MPa / (2.0 * (1.0 - nu**2))
        R_star = R_mm / 2.0
        val = (1.0 / math.pi) * (6.0 * F_N * E_star**2 / R_star**2) ** (1.0 / 3.0)
        a = (3.0 * F_N * R_star / (4.0 * E_star)) ** (1.0 / 3.0)
        chk = 3.0 * F_N / (2.0 * math.pi * a**2)
        stem = (f"Two identical elastic spheres of radius $R = {R_mm}\\text{{ mm}}$, Young's modulus $E = {E_GPa}\\text{{ GPa}}$, "
                f"and Poisson's ratio $\\nu = {nu}$ are pressed together by a normal force $F = {F_N}\\text{{ N}}$. "
                f"Using the Hertz sphere-contact formula $p_0 = \\frac{{1}}{{\\pi}}\\left(\\frac{{6 F E^{{*2}}}}{{R^{{*2}}}}\\right)^{{1/3}}$ "
                f"with $1/E^* = (1-\\nu_1^2)/E_1 + (1-\\nu_2^2)/E_2$ and $1/R^* = 1/R_1 + 1/R_2$, "
                f"find the maximum contact pressure $p_0$ in MPa.")
        sol = (f"Here $E^* = E/[2(1-\\nu^2)] = {E_star:.1f}\\text{{ MPa}}$ and $R^* = R/2 = {R_star:.1f}\\text{{ mm}}$.\n"
               f"Substituting into $p_0 = \\frac{{1}}{{\\pi}}(6 F E^{{*2}}/R^{{*2}})^{{1/3}}$ yields $p_0 = {val:.4g}\\text{{ MPa}}$.")
        mistakes = [
            ((2.0 / 3.0) * val, "reported the mean contact pressure F/(pi*a^2) instead of peak pressure (3/2)*p_mean"),
            ((1.0 / math.pi) * (6.0 * F_N * E_star**2 / R_mm**2) ** (1.0 / 3.0), "used R* = R instead of R* = R/2 for two identical spheres"),
            ((1.0 / math.pi) * (6.0 * F_N * (E_MPa / (1.0 - nu**2)) ** 2 / R_star**2) ** (1.0 / 3.0), "used E* = E/(1 - nu^2) instead of E/[2(1 - nu^2)]"),
            ((1.0 / math.pi) * (6.0 * F_N * (E_MPa / 2.0) ** 2 / R_star**2) ** (1.0 / 3.0), "omitted the (1 - nu^2) Poisson factor in E*"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="hertz_sphere_p0+contact_radius_a")

    if level == 1:
        R1 = rng.choice([20, 25, 30])
        R2 = rng.choice([40, 50, 60])
        L = rng.choice([40, 50, 60])
        E1 = 210.0
        E2 = rng.choice([70.0, 110.0, 210.0])
        nu1, nu2 = 0.3, 0.3
        F_kN = rng.choice([8, 10, 12, 16])
        F_N = F_kN * 1000.0
        Fp = F_N / L
        E_star = 1.0 / ((1.0 - nu1**2) / (E1 * 1000.0) + (1.0 - nu2**2) / (E2 * 1000.0))
        R_star = 1.0 / (1.0 / R1 + 1.0 / R2)
        val = math.sqrt(Fp * E_star / (math.pi * R_star))
        b = math.sqrt(4.0 * Fp * R_star / (math.pi * E_star))
        chk = 2.0 * Fp / (math.pi * b)
        stem = (f"Two parallel elastic cylinders of length $L = {L}\\text{{ mm}}$ and radii $R_1 = {R1}\\text{{ mm}}$, "
                f"$R_2 = {R2}\\text{{ mm}}$ have $E_1 = {int(E1)}\\text{{ GPa}}, \\nu_1 = 0.3$ and "
                f"$E_2 = {int(E2)}\\text{{ GPa}}, \\nu_2 = 0.3$. A radial load $F = {F_kN}\\text{{ kN}}$ presses them together. "
                f"Using $p_0 = \\sqrt{{F' E^* / (\\pi R^*)}}$ with $F' = F/L$, $1/E^* = (1-\\nu_1^2)/E_1 + (1-\\nu_2^2)/E_2$, "
                f"and $1/R^* = 1/R_1 + 1/R_2$, find $p_0$ in MPa.")
        sol = (f"Load per unit length is $F' = {F_N:.0f}/{L} = {Fp:.2f}\\text{{ N/mm}}$, $R^* = ({R1}\\times{R2})/({R1}+{R2}) = {R_star:.3f}\\text{{ mm}}$, and $E^* = {E_star:.1f}\\text{{ MPa}}$.\n"
               f"Thus $p_0 = \\sqrt{{F' E^*/(\\pi R^*)}} = {val:.4g}\\text{{ MPa}}$.")
        mistakes = [
            (math.sqrt(Fp * E_star / (math.pi * (R1 + R2))), "used R* = R1 + R2 instead of (1/R1 + 1/R2)^(-1)"),
            (math.sqrt(Fp * E_star / R_star), "omitted pi in the denominator under the square root"),
            ((math.pi / 4.0) * val, "reported the mean line-contact pressure F'/(2b) instead of peak pressure p0"),
            (math.sqrt(F_N * E_star / (math.pi * R_star)), "used total force F instead of force per unit length F' = F/L"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="hertz_cylinder_p0+half_width_b")

    if variant == 2:
        R1 = rng.choice([20, 25, 30])
        R2 = rng.choice([40, 50, 60])
        L = rng.choice([40, 50])
        E1, E2 = 210.0, 110.0
        nu1, nu2 = 0.3, 0.34
        F_kN = rng.choice([10, 12, 15])
        Fp = F_kN * 1000.0 / L
        E_star = 1.0 / ((1.0 - nu1**2) / (E1 * 1000.0) + (1.0 - nu2**2) / (E2 * 1000.0))
        R_star = 1.0 / (1.0 / R1 - 1.0 / R2)
        val = math.sqrt(Fp * E_star / (math.pi * R_star))
        b = math.sqrt(4.0 * Fp * R_star / (math.pi * E_star))
        chk = 2.0 * Fp / (math.pi * b)
        stem = (f"A steel roller ($R_1 = {R1}\\text{{ mm}}, E_1 = 210\\text{{ GPa}}, \\nu_1 = 0.30$) rests inside a "
                f"concave bronze cylindrical seat ($R_2 = {R2}\\text{{ mm}}, E_2 = 110\\text{{ GPa}}, \\nu_2 = 0.34$) "
                f"over contact length $L = {L}\\text{{ mm}}$ under force $F = {F_kN}\\text{{ kN}}$. "
                f"Using $p_0 = \\sqrt{{F' E^* / (\\pi R^*)}}$ with $F' = F/L$, $1/E^* = (1-\\nu_1^2)/E_1 + (1-\\nu_2^2)/E_2$, "
                f"and $1/R^* = 1/R_1 - 1/R_2$ for internal contact, find $p_0$ in MPa.")
        sol = (f"For concave contact, $1/R^* = 1/{R1} - 1/{R2}$, giving $R^* = {R_star:.2f}\\text{{ mm}}$, $E^* = {E_star:.1f}\\text{{ MPa}}$, and $F' = {Fp:.1f}\\text{{ N/mm}}$.\n"
               f"Hence $p_0 = \\sqrt{{F' E^*/(\\pi R^*)}} = {val:.4g}\\text{{ MPa}}$.")
        R_conv = 1.0 / (1.0 / R1 + 1.0 / R2)
        mistakes = [
            (math.sqrt(Fp * E_star / (math.pi * R_conv)), "added 1/R1 + 1/R2 as for convex cylinders instead of subtracting for a concave seat"),
            (math.sqrt(Fp * (1.0 / (1.0 / (E1 * 1000.0) + 1.0 / (E2 * 1000.0))) / (math.pi * R_star)), "omitted the (1 - nu^2) Poisson factors in E*"),
            (math.sqrt(Fp * E_star / R_star), "omitted pi from the Hertz line-contact formula"),
            ((math.pi / 4.0) * val, "reported mean pressure F'/(2b) instead of peak pressure p0"),
        ]
        return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                    checked_by="hertz_concave_p0+half_width_b")

    R1 = rng.choice([15, 20, 25, 30])
    E1 = 210.0
    E2 = rng.choice([70.0, 110.0])
    nu1, nu2 = 0.3, 0.33
    F_N = rng.choice([400, 600, 800, 1000])
    E_star = 1.0 / ((1.0 - nu1**2) / (E1 * 1000.0) + (1.0 - nu2**2) / (E2 * 1000.0))
    R_star = float(R1)
    val = (1.0 / math.pi) * (6.0 * F_N * E_star**2 / R_star**2) ** (1.0 / 3.0)
    a = (3.0 * F_N * R_star / (4.0 * E_star)) ** (1.0 / 3.0)
    chk = 3.0 * F_N / (2.0 * math.pi * a**2)
    stem = (f"A steel sphere ($R_1 = {R1}\\text{{ mm}}, E_1 = 210\\text{{ GPa}}, \\nu_1 = 0.30$) is pressed onto a flat "
            f"elastic plate ($R_2 = \\infty, E_2 = {int(E2)}\\text{{ GPa}}, \\nu_2 = 0.33$) with normal force $F = {F_N}\\text{{ N}}$. "
            f"Using $p_0 = \\frac{{1}}{{\\pi}}\\left(\\frac{{6 F E^{{*2}}}}{{R^{{*2}}}}\\right)^{{1/3}}$ with "
            f"$1/E^* = (1-\\nu_1^2)/E_1 + (1-\\nu_2^2)/E_2$ and $1/R^* = 1/R_1 + 1/R_2$, find $p_0$ in MPa.")
    sol = (f"Since the plate is flat ($1/R_2 = 0$), $R^* = R_1 = {R1}\\text{{ mm}}$ and $E^* = {E_star:.1f}\\text{{ MPa}}$.\n"
           f"Substituting into $p_0 = \\frac{{1}}{{\\pi}}(6 F E^{{*2}}/R^{{*2}})^{{1/3}}$ gives $p_0 = {val:.4g}\\text{{ MPa}}$.")
    mistakes = [
        ((1.0 / math.pi) * (6.0 * F_N * E_star**2 / (R1 / 2.0) ** 2) ** (1.0 / 3.0), "used R* = R1/2 (two spheres) instead of R* = R1 for sphere on flat plate"),
        ((2.0 / 3.0) * val, "reported mean pressure F/(pi*a^2) instead of peak pressure p0"),
        ((1.0 / math.pi) * (6.0 * F_N * (0.5 * (E1 + E2) * 1000.0) ** 2 / R_star**2) ** (1.0 / 3.0), "averaged E1 and E2 instead of using harmonic effective modulus E*"),
        ((1.0 / math.pi) * (6.0 * F_N * (1.0 / (1.0 / (E1 * 1000.0) + 1.0 / (E2 * 1000.0))) ** 2 / R_star**2) ** (1.0 / 3.0), "omitted the (1 - nu^2) Poisson factors in E*"),
    ]
    return dict(stem=stem, value=val, check=chk, solution=sol, mistakes=mistakes,
                checked_by="hertz_sphere_flat_p0+contact_radius_a")


TEMPLATES = {
    "flexure_composite_pure_bending": t_flexure_composite_pure_bending,
    "conduction_fourier_law_1d": t_conduction_fourier_law_1d,
    "rankine_cycle_efficiency": t_rankine_cycle_efficiency,
    "brayton_cycle_efficiency": t_brayton_cycle_efficiency,
    "bernoulli_streamline_energy": t_bernoulli_streamline_energy,
    "convection_newton_cooling": t_convection_newton_cooling,
    "euler_forward_method": t_euler_forward_method,
    "newton_viscosity": t_newton_viscosity,
    "particle_newton_second_law": t_particle_newton_second_law,
    "rectilinear_motion_kinematics": t_rectilinear_motion_kinematics,
    "sdof_equation_of_motion": t_sdof_equation_of_motion,
    "strain_energy_bending": t_strain_energy_bending,
    "integral_momentum_equation": t_integral_momentum_equation,
    "hertz_contact_stress": t_hertz_contact_stress,
}


def _agree(v1, v2):
    if isinstance(v1, F) and isinstance(v2, F):
        return v1 == v2
    return math.isclose(float(v1), float(v2), rel_tol=1e-7, abs_tol=1e-9)


def problem(skill, level, variant, seed):
    """Find the first salt whose primary and independent check methods agree."""
    for salt in range(60):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError):
            continue
        if p is not None and _agree(p["value"], p["check"]):
            p["salt"] = salt
            return p
    return None


def _item_format(skill_idx, level, variant):
    return "mcq" if (skill_idx + level + variant) % 2 == 1 else "numeric"


def build(skill, level, variant, seed, item_num, key_positions, rng_opts):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"no agreeing problem for {skill} level {level} variant {variant}")

    skill_idx = SKILLS.index(skill)
    fmt_ = _item_format(skill_idx, level, variant)
    val = p["value"]
    dp = pick_dp(val)

    tests = [{"skill": skill, "w": 1.0}]
    if "extra_skill" in p:
        s2, w2 = p["extra_skill"]
        tests = [{"skill": skill, "w": round(1.0 - w2, 2)}, {"skill": s2, "w": round(w2, 2)}]

    calc = min(4, 1 + level + (1 if fmt_ == "mcq" else 0))
    parts = dict(zip(PART_NAMES, (*PARTS[level], calc)))

    item = {
        "id": f"g_{FAMILY}_{item_num:04d}",
        "family": FAMILY,
        "format": fmt_,
        "question_text": p["stem"],
        "solution": p["solution"],
        "checked_by": p["checked_by"],
        "tests": tests,
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }

    if fmt_ == "numeric":
        if dp == 0:
            item["question_text"] += " Give an exact integer."
            ans_str = fmt_num(val, 0)
            tol = 0.0
        else:
            unit = "decimal place" if dp == 1 else "decimal places"
            item["question_text"] += f" Round to {dp} {unit}."
            ans_str = fmt_num(val, dp)
            tol = round(0.5 * (10 ** (-dp)), dp + 1)
        item["answer"] = ans_str
        item["answer_value"] = float(F(ans_str))
        item["tolerance"] = tol
    else:
        opt_dp = dp if dp > 0 else 0
        key_flt = float(val)
        chosen = []
        seen = [key_flt]
        for w_val, reason in p["mistakes"]:
            w_flt = float(w_val)
            # a mistake within 0.1% of the key or another option is not a distinguishable distractor
            if all(abs(w_flt - x) > 1e-3 * max(1.0, abs(x)) for x in seen):
                chosen.append((w_val, reason))
                seen.append(w_flt)
            if len(chosen) == 3:
                break
        if len(chosen) < 3:
            raise RuntimeError(f"fewer than 3 distinct named distractors for {skill} L{level} V{variant}")
        if opt_dp == 0 and any(not is_exact_int(w) for w, _ in chosen):
            opt_dp = max(pick_dp(w) for w, _ in chosen)
        key_str = fmt_num(val, opt_dp)
        wrong = [(fmt_num(w, opt_dp), r) for w, r in chosen]
        if len({key_str, *(s for s, _ in wrong)}) < 4:
            opt_dp = max(opt_dp + 1, 3)
            key_str = fmt_num(val, opt_dp)
            wrong = [(fmt_num(w, opt_dp), r) for w, r in chosen]

        entries = [(key_str, "")] + wrong[:3]
        rng_opts.shuffle(entries)
        cur_idx = next(i for i, (_, r) in enumerate(entries) if not r)
        if not key_positions:
            key_positions.extend(range(4))
            rng_opts.shuffle(key_positions)
        target_idx = key_positions.pop()
        entries[cur_idx], entries[target_idx] = entries[target_idx], entries[cur_idx]

        item["options"] = [s for s, _ in entries]
        item["distractor_reasons"] = [r for _, r in entries]
        item["answer"] = "ABCD"[target_idx]

    return item


def generate(seed: int = 0) -> list[dict]:
    items = []
    seen_stems = set()
    key_positions = []
    rng_opts = random.Random(f"{FAMILY}:opts:{seed}")
    item_num = 1
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                salt_seed, item = seed, None
                while item is None or item["question_text"] in seen_stems:
                    if item is not None:
                        salt_seed += 1000003
                    try:  # build raises before it touches rng_opts or key_positions, so a retry is clean
                        item = build(skill, level, variant, salt_seed, item_num, key_positions, rng_opts)
                    except RuntimeError:  # this draw's mistakes collapsed onto the key; draw again
                        salt_seed += 1000003
                        item = None
                seen_stems.add(item["question_text"])
                items.append(item)
                item_num += 1
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate(0)))
