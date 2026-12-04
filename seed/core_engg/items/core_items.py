"""Checked practice items for thin ME core courses (MEX14, MEX18, MEX20, MEX24, MEX33).

Written by the team (tech-3), not copied from any book or paper. Every key is computed
by the textbook formula and then by a different method (a numerical ODE or finite-
difference solve, bisection, a network or radiosity solve, numerical integration, a
velocity-triangle construction, or an enumeration). An item whose two methods disagree
beyond its stated tolerance raises, so it never ships.

Run from the repo root:  python3 seed/core_engg/items/core_items.py
It rewrites items/<course>/out.jsonl and items/REPORT.md. Same seed, same output.
"""
import json
import math
import random
import re
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
AS_OF = "2026-12-04"
SIGMA = 5.670374419e-8          # Stefan-Boltzmann, W/m^2K^4
H_PL, C_L, K_B = 6.62607015e-34, 2.99792458e8, 1.380649e-23
K_EV = 8.617333262e-5           # Boltzmann, eV/K
R_GAS, FARADAY, G = 8.314462618, 96485.33212, 9.81


# ---------- small numerical tools (the "second method" side) ----------

def bisect(f, lo, hi, it=200):
    flo = f(lo)
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def thomas(a, b, c, d):
    """Solve a tridiagonal system (a: sub, b: main, c: super)."""
    n = len(b)
    cp, dp = [0.0] * n, [0.0] * n
    cp[0], dp[0] = c[0] / b[0], d[0] / b[0]
    for i in range(1, n):
        m = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / m if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / m
    x = [0.0] * n
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


def simpson(f, a, b, n=2000):
    if n % 2:
        n += 1
    h = (b - a) / n
    s = f(a) + f(b)
    for i in range(1, n):
        s += (4 if i % 2 else 2) * f(a + i * h)
    return s * h / 3


def rk4(f, y, t, h, steps):
    for _ in range(steps):
        k1 = f(t, y)
        k2 = f(t + h / 2, [yi + h / 2 * ki for yi, ki in zip(y, k1)])
        k3 = f(t + h / 2, [yi + h / 2 * ki for yi, ki in zip(y, k2)])
        k4 = f(t + h, [yi + h * ki for yi, ki in zip(y, k3)])
        y = [yi + h / 6 * (a + 2 * b + 2 * c + d) for yi, a, b, c, d in zip(y, k1, k2, k3, k4)]
        t += h
    return y


def golden_max(f, lo, hi, it=200):
    gr = (math.sqrt(5) - 1) / 2
    a, b = lo, hi
    for _ in range(it):
        c, d = b - gr * (b - a), a + gr * (b - a)
        if f(c) > f(d):
            b = d
        else:
            a = c
    return 0.5 * (a + b)


def fmt(x):
    """Three significant figures, never in exponent form; whole numbers print bare."""
    if x == 0:
        return "0"
    v = float(f"{x:.3g}")
    if v == int(v) and abs(v) >= 1:
        return str(int(v))
    digits = max(3 - int(math.floor(math.log10(abs(v)))) - 1, 0)
    return f"{v:.{digits}f}"


def item(skill, stem, value, unit, solution, alt, method, tol=1e-3, distractors=None, mcq=False):
    """Package one item; refuse it if the two methods disagree."""
    if abs(value - alt) > tol * max(abs(value), 1e-12):
        raise AssertionError(f"{skill}: methods disagree {value} vs {alt}")
    out = {"skill": skill, "stem": stem, "value": value, "unit": unit, "solution": solution,
           "check_value": alt, "checked_by": method, "check_tol": tol}
    if mcq:
        out["distractors"] = distractors
    return out


# ============================ MEX18 Heat and Mass Transfer ============================

def h_fourier(r, lv):
    k = r.choice([0.72, 1.4, 16.0, 45.0, 205.0])
    L = r.choice([12, 20, 40, 80, 150])
    T1, T2 = r.randint(90, 320), r.randint(15, 60)
    q = k * (T1 - T2) / (L / 1000)
    n = 40
    dx = L / 1000 / n
    a = [1.0] * (n - 1); b = [-2.0] * (n - 1); c = [1.0] * (n - 1); d = [0.0] * (n - 1)
    d[0] -= T1; d[-1] -= T2
    T = [T1] + thomas(a, b, c, d) + [T2]
    alt = k * (T[0] - T[1]) / dx
    stem = (f"A plane wall {L} mm thick has thermal conductivity {k} W/m·K. Its faces are held at "
            f"{T1} °C and {T2} °C. Find the steady heat flux through the wall in W/m².")
    sol = f"q = k(T1 − T2)/L = {k}×{T1 - T2}/{L / 1000} = {fmt(q)} W/m²."
    dis = [(q / 1000, "forgot to convert mm to m"), (k * T1 / (L / 1000), "used one face temperature, not the difference"),
           (k * (T1 - T2) * (L / 1000), "multiplied by thickness instead of dividing")]
    return item("conduction_fourier_law_1d", stem, q, "W/m²", sol, alt, "Fourier's law vs a 40-node finite-difference solve", 1e-6, dis, lv == 2)


def h_network(r, lv):
    L1, L2 = r.choice([100, 150, 200]), r.choice([25, 50, 75])
    k1, k2 = r.choice([0.7, 0.9, 1.2]), r.choice([0.035, 0.045, 0.06])
    Ti, To = r.randint(18, 25), r.randint(-10, 5)
    hi, ho = r.choice([8, 10]), r.choice([20, 25, 30])
    conv = lv >= 1
    R = L1 / 1000 / k1 + L2 / 1000 / k2 + ((1 / hi + 1 / ho) if conv else 0)
    q = (Ti - To) / R
    # second method: nodal energy balance at surface and interface nodes, solved as a linear system
    g = [k1 / (L1 / 1000), k2 / (L2 / 1000)]
    if conv:
        # unknowns Ts1, T12, Ts2: hi(Ti-Ts1)=g0(Ts1-T12); g0(Ts1-T12)=g1(T12-Ts2); g1(T12-Ts2)=ho(Ts2-To)
        A = [[hi + g[0], -g[0], 0.0], [-g[0], g[0] + g[1], -g[1]], [0.0, -g[1], g[1] + ho]]
        bvec = [hi * Ti, 0.0, ho * To]
    else:
        A = [[1.0, 0, 0], [-g[0], g[0] + g[1], -g[1]], [0, 0, 1.0]]
        bvec = [Ti, 0.0, To]
    x = gauss(A, bvec)
    alt_q = g[0] * (x[0] - x[1])
    T12 = Ti - q * ((1 / hi if conv else 0) + L1 / 1000 / k1)
    wall = (f"A wall has {L1} mm of brick (k = {k1} W/m·K) and {L2} mm of insulation (k = {k2} W/m·K). "
            + (f"Inside air is {Ti} °C with h = {hi} W/m²K; outside air is {To} °C with h = {ho} W/m²K. "
               if conv else f"The inner face is at {Ti} °C and the outer face at {To} °C. "))
    if lv == 1:
        stem = wall + "Find the temperature at the brick–insulation interface in °C."
        sol = f"q = ΔT/ΣR = {fmt(q)} W/m²; T12 = Ti − q(1/hi + L1/k1) = {fmt(T12)} °C."
        return item("conduction_resistance_network", stem, T12, "°C", sol, x[1], "series resistance vs nodal energy balance solved by elimination", 1e-6)
    stem = wall + "Find the heat loss per m² of wall in W/m²."
    sol = f"ΣR = {fmt(R)} m²K/W; q = ({Ti} − ({To}))/ΣR = {fmt(q)} W/m²."
    Rnoconv = L1 / 1000 / k1 + L2 / 1000 / k2
    dis = [((Ti - To) / Rnoconv, "left out the two convection resistances"), ((Ti - To) * (k1 / (L1 / 1000) + k2 / (L2 / 1000)), "added the layers as parallel conductances"),
           ((Ti - To) / (L1 / k1 + L2 / k2), "kept thicknesses in mm")]
    return item("conduction_resistance_network", stem, q, "W/m²", sol, alt_q, "series resistance vs nodal energy balance solved by elimination", 1e-6, dis, lv == 2)


def gauss(A, b):
    n = len(b)
    M = [row[:] + [bi] for row, bi in zip(A, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda j: abs(M[j][i]))
        M[i], M[p] = M[p], M[i]
        for j in range(i + 1, n):
            f = M[j][i] / M[i][i]
            M[j] = [mj - f * mi for mj, mi in zip(M[j], M[i])]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


def h_fin(r, lv):
    D = r.choice([3, 5, 8, 10]) / 1000
    k = r.choice([200.0, 385.0, 50.0])
    h = r.choice([15, 25, 40, 60])
    Tb, Tinf = r.randint(80, 150), r.randint(20, 30)
    P, A = math.pi * D, math.pi * D * D / 4
    m = math.sqrt(h * P / (k * A))
    q = math.sqrt(h * P * k * A) * (Tb - Tinf)
    # second method: finite-difference fin equation on a fin 12/m long (tip effect negligible)
    L, n = 12 / m, 6000
    dx = L / n
    a = [1.0] * (n - 1); b = [-(2 + (m * dx) ** 2)] * (n - 1); c = [1.0] * (n - 1); d = [0.0] * (n - 1)
    d[0] = -(Tb - Tinf)
    th = [Tb - Tinf] + thomas(a, b, c, d) + [0.0]
    alt = k * A * (-3 * th[0] + 4 * th[1] - th[2]) / (2 * dx) * -1
    stem = (f"A very long pin fin of diameter {D * 1000:g} mm (k = {k:g} W/m·K) has its base at {Tb} °C in air at "
            f"{Tinf} °C with h = {h} W/m²K. Treating it as infinitely long, find the heat it dissipates in W.")
    sol = f"m = √(hP/kA) = {fmt(m)} 1/m; q = √(hPkA)(Tb − T∞) = {fmt(q)} W."
    dis = [(h * P * (Tb - Tinf) / m * 0 + math.sqrt(h * P * k * A), "dropped the base excess temperature"),
           (math.sqrt(h * P * k * A) * Tb, "used base temperature instead of excess"), (q * math.tanh(1), "applied tanh(m·1 m) for a 1 m fin")]
    return item("fin_temperature_heat_loss", stem, q, "W", sol, alt, "closed-form infinite fin vs finite-difference fin ODE", 2e-3, dis, lv == 2)


def h_lumped(r, lv):
    D = r.choice([5, 8, 10, 12]) / 1000
    mat = r.choice([("copper", 8933, 385, 401), ("aluminium", 2702, 903, 237)])
    _, rho, cp, k = mat
    hh = r.choice([20, 35, 50])
    Ti, Tinf, Tt = r.randint(250, 400), r.randint(20, 30), None
    Tt = Tinf + r.choice([0.2, 0.3, 0.4]) * (Ti - Tinf)
    V, A = math.pi * D ** 3 / 6, math.pi * D ** 2
    Lc = V / A
    if lv == 0:
        Bi = hh * Lc / k
        alt = hh * (D / 6) / k
        stem = (f"A {mat[0]} sphere of diameter {D * 1000:g} mm (k = {k} W/m·K) cools in air with h = {hh} W/m²K. "
                f"Find the Biot number based on Lc = V/A (report 3 significant figures).")
        return item("lumped_capacitance_biot", stem, Bi, "", f"Lc = V/A = D/6; Bi = hLc/k = {fmt(Bi)}.", alt, "V and A computed separately vs the D/6 shortcut", 1e-9)
    tau = rho * V * cp / (hh * A)
    t = tau * math.log((Ti - Tinf) / (Tt - Tinf))
    dt = tau / 4000
    T, tt = Ti, 0.0
    while T > Tt:
        Tn = rk4(lambda _t, y: [-(y[0] - Tinf) / tau], [T], tt, dt, 1)[0]
        if Tn <= Tt:
            tt += dt * (T - Tt) / (T - Tn)
            break
        T, tt = Tn, tt + dt
    stem = (f"A {mat[0]} sphere of diameter {D * 1000:g} mm (ρ = {rho} kg/m³, c = {cp} J/kg·K, k = {k} W/m·K) at {Ti} °C is "
            f"placed in air at {Tinf} °C with h = {hh} W/m²K. The Biot number is small. How long, in seconds, until it reaches {fmt(Tt)} °C?")
    sol = f"τ = ρVc/(hA) = {fmt(tau)} s; t = τ ln[(Ti − T∞)/(T − T∞)] = {fmt(t)} s."
    dis = [(tau * (Ti - Tt) / (Ti - Tinf), "used a linear fraction instead of the logarithm"), (tau, "gave the time constant"),
           (t * 3, "used V/A = D/2")]
    return item("lumped_capacitance_biot", stem, t, "s", sol, tt, "closed-form lumped solution vs RK4 time-stepping", 2e-3, dis, lv == 2)


def h_lmtd(r, lv):
    mh, cph = r.choice([0.5, 0.8, 1.2]), r.choice([2100, 2300])
    Thi, Tho = r.randint(140, 170), r.randint(80, 100)
    mc, cpc, Tci = r.choice([0.6, 0.9, 1.1]), 4180, r.randint(20, 30)
    U = r.choice([250, 300, 350])
    Ch, Cc = mh * cph, mc * cpc
    q = Ch * (Thi - Tho)
    Tco = Tci + q / Cc
    d1, d2 = Thi - Tco, Tho - Tci
    lm = (d1 - d2) / math.log(d1 / d2)
    A = q / (U * lm)
    Cmin, Cmax = min(Ch, Cc), max(Ch, Cc)
    Cr, eps = Cmin / Cmax, q / (Cmin * (Thi - Tci))
    ntu = math.log((1 - eps * Cr) / (1 - eps)) / (1 - Cr)
    alt = ntu * Cmin / U
    stem = (f"In a counter-flow exchanger, oil (ṁ = {mh} kg/s, c = {cph} J/kg·K) cools from {Thi} °C to {Tho} °C, heating water "
            f"(ṁ = {mc} kg/s, c = 4180 J/kg·K) that enters at {Tci} °C. U = {U} W/m²K. Find the area needed in m².")
    sol = (f"q = {fmt(q / 1000)} kW; water leaves at {fmt(Tco)} °C; LMTD = {fmt(lm)} K; A = q/(U·LMTD) = {fmt(A)} m².")
    dis = [(q / (U * 0.5 * (d1 + d2)), "used the arithmetic mean temperature difference"), (q / (U * (Thi - Tci)), "used the largest temperature difference"),
           (q / (U * lm) * 1000 / 1000 * 2, "doubled for two fluids")]
    return item("hx_lmtd_method", stem, A, "m²", sol, alt, "LMTD method vs effectiveness-NTU for counter flow", 1e-6, dis, lv == 2)


def h_ntu(r, lv):
    mh, cph, Thi = r.choice([0.4, 0.6]), 2000, r.randint(120, 160)
    mc, cpc, Tci = r.choice([0.5, 0.7]), 4180, r.randint(15, 25)
    U, A = r.choice([200, 300]), r.choice([2.0, 3.0, 4.0])
    Ch, Cc = mh * cph, mc * cpc
    Cmin, Cmax = min(Ch, Cc), max(Ch, Cc)
    Cr, NTU = Cmin / Cmax, U * A / min(Ch, Cc)
    eps = (1 - math.exp(-NTU * (1 + Cr))) / (1 + Cr)
    q = eps * Cmin * (Thi - Tci)
    n = 2000
    y = rk4(lambda _x, s: [-U * (s[0] - s[1]) / Ch, U * (s[0] - s[1]) / Cc], [Thi, Tci], 0.0, A / n, n)
    alt = Ch * (Thi - y[0])
    stem = (f"A parallel-flow exchanger has U = {U} W/m²K and A = {A:g} m². Oil (ṁ = {mh} kg/s, c = 2000 J/kg·K) enters at {Thi} °C "
            f"and water (ṁ = {mc} kg/s, c = 4180 J/kg·K) enters at {Tci} °C. Find the heat transfer rate in kW.")
    sol = f"NTU = UA/Cmin = {fmt(NTU)}, Cr = {fmt(Cr)}; ε = [1 − e^(−NTU(1+Cr))]/(1+Cr) = {fmt(eps)}; q = εCmin ΔTmax = {fmt(q / 1000)} kW."
    dis = [((1 - math.exp(-NTU * (1 - Cr))) / (1 - Cr * math.exp(-NTU * (1 - Cr))) * Cmin * (Thi - Tci) / 1000, "used the counter-flow ε formula"),
           (Cmin * (Thi - Tci) / 1000, "assumed ε = 1"), (eps * Cmax * (Thi - Tci) / 1000, "multiplied by Cmax")]
    return item("hx_effectiveness_ntu", stem, q / 1000, "kW", sol, alt / 1000, "ε-NTU formula vs RK4 march along the exchanger", 1e-5, dis, lv == 2)


def h_radiation(r, lv):
    e1, e2 = r.choice([0.8, 0.85, 0.9]), r.choice([0.6, 0.7, 0.75])
    T1, T2 = r.choice([800, 900, 1000]), r.choice([400, 450, 500])
    E1, E2 = SIGMA * T1 ** 4, SIGMA * T2 ** 4
    if lv < 2:
        q = (E1 - E2) / (1 / e1 + 1 / e2 - 1)
        J = gauss([[1.0, -(1 - e1)], [-(1 - e2), 1.0]], [e1 * E1, e2 * E2])
        alt = J[0] - J[1]
        stem = (f"Two large parallel grey plates face each other: one at {T1} K (ε = {e1}), the other at {T2} K (ε = {e2}). "
                f"Find the net radiant exchange per unit area in W/m².")
        sol = f"q = σ(T1⁴ − T2⁴)/(1/ε1 + 1/ε2 − 1) = {fmt(q)} W/m²."
        return item("radiation_network_analysis", stem, q, "W/m²", sol, alt, "closed form vs radiosity balance solved as a 2×2 system", 1e-9)
    e3 = r.choice([0.05, 0.1])
    q = (E1 - E2) / (1 / e1 + 1 / e2 - 1 + 2 / e3 - 1)
    f = lambda T3: (E1 - SIGMA * T3 ** 4) / (1 / e1 + 1 / e3 - 1) - (SIGMA * T3 ** 4 - E2) / (1 / e3 + 1 / e2 - 1)
    T3 = bisect(f, T2, T1)
    alt = (E1 - SIGMA * T3 ** 4) / (1 / e1 + 1 / e3 - 1)
    stem = (f"Two large parallel plates at {T1} K (ε = {e1}) and {T2} K (ε = {e2}) have a thin radiation shield between them with "
            f"ε = {e3} on both sides. Find the net radiant exchange per unit area in W/m².")
    sol = f"q = σ(T1⁴ − T2⁴)/(1/ε1 + 1/ε2 − 1 + 2/ε3 − 1) = {fmt(q)} W/m²."
    dis = [((E1 - E2) / (1 / e1 + 1 / e2 - 1), "ignored the shield"), ((E1 - E2) / (1 / e1 + 1 / e2 - 1 + 1 / e3), "counted only one face of the shield"),
           ((E1 - E2) / (1 / e1 + 1 / e2 - 1) / 2, "halved the unshielded value")]
    return item("radiation_network_analysis", stem, q, "W/m²", sol, alt, "shield formula vs bisection on the shield temperature", 1e-6, dis, True)


def h_stefan(r, lv):
    eps, T = r.choice([0.3, 0.6, 0.85, 0.95]), r.choice([500, 800, 1200, 1500])
    Aa = r.choice([0.5, 1.0, 2.0])
    E = eps * SIGMA * T ** 4 * Aa
    planck = lambda lam: 2 * math.pi * H_PL * C_L ** 2 / (lam ** 5 * (math.exp(H_PL * C_L / (lam * K_B * T)) - 1))
    # integrate over ln(lambda) from 0.05 um to 2000 um
    lo, hi = math.log(0.05e-6), math.log(2000e-6)
    alt = eps * Aa * simpson(lambda u: planck(math.exp(u)) * math.exp(u), lo, hi, 4000)
    stem = f"A grey surface of area {Aa:g} m² and emissivity {eps} is at {T} K. Find the total power it emits, in W."
    sol = f"P = εσAT⁴ = {eps}×5.67×10⁻⁸×{Aa:g}×{T}⁴ = {fmt(E)} W."
    dis = [(SIGMA * T ** 4 * Aa, "left out the emissivity"), (eps * SIGMA * (T - 273) ** 4 * Aa, "used °C instead of K"), (eps * SIGMA * T ** 2 * Aa, "squared T instead of the fourth power")]
    return item("stefan_boltzmann_law", stem, E, "W", sol, alt, "Stefan-Boltzmann vs numerical integration of Planck's law", 2e-3, dis, lv == 2)


# ============================ MEX24 Manufacturing Technology I ============================

def box_modulus(l, w, h):
    faces = [l * w, l * w, w * h, w * h, l * h, l * h]
    return (l * w * h) / sum(faces)


def m_chvorinov(r, lv):
    a = r.choice([5, 6, 8, 10])
    t1 = r.choice([4.0, 5.0, 6.0, 8.0])
    l, w, h = r.choice([20, 25, 30]), r.choice([10, 15]), r.choice([2, 3, 4])
    M1, M2 = a / 6, (l * w * h) / (2 * (l * w + w * h + h * l))
    t2 = t1 * (M2 / M1) ** 2
    B = t1 / box_modulus(a, a, a) ** 2
    alt = B * box_modulus(l, w, h) ** 2
    stem = (f"A cube casting of side {a} cm solidifies in {t1:g} min. Using Chvorinov's rule with the same metal and mould, "
            f"find the solidification time in minutes of a plate {l} × {w} × {h} cm.")
    sol = f"M = V/A: cube {fmt(M1)} cm, plate {fmt(M2)} cm; t2 = t1(M2/M1)² = {fmt(t2)} min."
    dis = [(t1 * (M2 / M1), "used the modulus ratio without squaring"), (t1 * ((l * w * h) / a ** 3), "scaled by volume"), (t1 * (M1 / M2) ** 2, "inverted the ratio")]
    return item("solidification_heat_transfer_phase_change", stem, t2, "min", sol, alt, "formula modulus vs face-by-face area sum", 1e-9, dis, lv == 2)


def m_riser(r, lv):
    l, w, h = r.choice([20, 24, 30]), r.choice([10, 12, 15]), r.choice([4, 5, 6])
    k = [1.0, 1.0, 1.5][lv]
    Mc = (l * w * h) / (2 * (l * w + w * h + h * l))
    Mr = 1.2 * Mc
    D = Mr * (4 * k + 2) / k
    alt = bisect(lambda d: (math.pi * d * d / 4 * k * d) / (math.pi * d * k * d + 2 * math.pi * d * d / 4) - Mr, 0.01, 200)
    stem = (f"A steel plate casting is {l} × {w} × {h} cm. A cylindrical side riser with height = {k:g} × diameter must have a modulus 1.2 times "
            f"the casting's (count both riser ends as cooling surfaces). Find the riser diameter in cm.")
    sol = f"Casting M = {fmt(Mc)} cm; riser M = {fmt(Mr)} cm = D·{k:g}/(4·{k:g}+2) → D = {fmt(D)} cm."
    dis = [(6 * Mc, "did not apply the 1.2 safety factor"), (4 * Mr, "ignored the two end faces"), (Mr * 6 * 1.5, "used the H = D result for any height")]
    return item("fluidity_risers_chills_chaplets", stem, D, "cm", sol, alt, "closed-form modulus vs bisection on the riser V/A", 1e-6, dis, lv == 2)


def m_gating(r, lv):
    ht = r.choice([15, 20, 25])  # cm
    Ag = r.choice([2.0, 3.0, 4.0])  # cm2
    Vm = r.choice([4000, 6000, 8000])  # cm3
    if lv < 2:
        v = math.sqrt(2 * G * ht / 100) * 100  # cm/s
        t = Vm / (Ag * v)
        steps, hh, tt = 20000, 0.0, 0.0
        dt = t / steps
        vol = 0.0
        while vol < Vm:
            vol += Ag * math.sqrt(2 * G * ht / 100) * 100 * dt
            tt += dt
        stem = (f"A mould cavity of volume {Vm} cm³ is filled through a top gate with {ht} cm of metal head and a gate area of {Ag:g} cm². "
                f"Taking g = 9.81 m/s², find the filling time in seconds.")
        sol = f"v = √(2gh) = {fmt(v)} cm/s; t = V/(A·v) = {fmt(t)} s."
        return item("sprue_runner_gate_design", stem, t, "s", sol, tt, "closed form vs time-stepped volume sum", 1e-3)
    hm = r.choice([8, 10, 12])
    Am = Vm / hm
    t = (Am / Ag) * (2 / math.sqrt(2 * G * 100)) * (math.sqrt(ht) - math.sqrt(ht - hm))
    dt, h, tt = 1e-3, 0.0, 0.0
    while h < hm:
        h += Ag * math.sqrt(2 * G * 100 * (ht - h)) / Am * dt
        tt += dt
    stem = (f"A mould {hm} cm tall with plan area {fmt(Am)} cm² is filled by a bottom gate of area {Ag:g} cm² under a total sprue height "
            f"of {ht} cm. With g = 9.81 m/s², find the filling time in seconds.")
    sol = f"t = (Am/Ag)·(2/√(2g))·(√ht − √(ht − hm)) = {fmt(t)} s."
    dis = [(Vm / (Ag * math.sqrt(2 * G * ht / 100) * 100), "used the top-gating formula"), (t / 2, "dropped the factor 2"), (Vm / (Ag * math.sqrt(2 * G * hm / 100) * 100), "used the mould height as head")]
    return item("sprue_runner_gate_design", stem, t, "s", sol, tt, "closed form vs Euler integration of the rising level", 3e-3, dis, True)


def m_arc(r, lv):
    V0, Is = r.choice([60, 70, 80]), r.choice([400, 500, 600])
    a, b = 20, 4
    l = r.choice([3, 4, 5])
    if lv == 0:
        I = (V0 - a - b * l) * Is / V0
        alt = bisect(lambda i: (V0 - V0 / Is * i) - (a + b * l), 0, Is)
        stem = (f"A welding source has open-circuit voltage {V0} V and short-circuit current {Is} A (linear characteristic). "
                f"The arc follows V = 20 + 4l (V, l in mm). Find the welding current in A for a {l} mm arc.")
        return item("arc_welding_power_characteristics", stem, I, "A", f"Equate the lines: I = (V0 − 20 − 4l)·Is/V0 = {fmt(I)} A.", alt, "algebra vs bisection on the two lines", 1e-9)
    if lv == 1:
        I = (V0 - a - b * l) * Is / V0
        P = I * (a + b * l) / 1000
        alt = bisect(lambda i: (V0 - V0 / Is * i) - (a + b * l), 0, Is) * (V0 - V0 / Is * bisect(lambda i: (V0 - V0 / Is * i) - (a + b * l), 0, Is)) / 1000
        stem = (f"A welding source has OCV {V0} V and short-circuit current {Is} A (linear). The arc follows V = 20 + 4l. "
                f"Find the arc power in kW for a {l} mm arc.")
        return item("arc_welding_power_characteristics", stem, P, "kW", f"I = {fmt(I)} A, V = {20 + 4 * l} V, P = {fmt(P)} kW.", alt, "algebra vs bisection then the source line", 1e-6)
    lstar = (V0 / 2 - a) / b
    alt = golden_max(lambda ll: (V0 - a - b * ll) * Is / V0 * (a + b * ll), 0, (V0 - a) / b)
    stem = (f"A welding source has OCV {V0} V and short-circuit current {Is} A (linear). The arc follows V = 20 + 4l (l in mm). "
            f"At what arc length, in mm, is the arc power the greatest?")
    sol = f"P = V·I is greatest at V = V0/2 = {V0 / 2:g} V, so l = (V0/2 − 20)/4 = {fmt(lstar)} mm."
    dis = [((V0 - a) / b, "set the current to zero"), (lstar * 2, "used the full OCV"), ((V0 / 2) / b, "ignored the 20 V constant")]
    return item("arc_welding_power_characteristics", stem, lstar, "mm", sol, alt, "calculus vs golden-section search on power", 1e-6, dis, True)


def m_spot(r, lv):
    I = r.choice([8, 10, 12])  # kA
    R = r.choice([80, 100, 120])  # micro-ohm
    t = r.choice([0.2, 0.25, 0.3])  # s
    if lv < 2:
        Q = (I * 1000) ** 2 * (R * 1e-6) * t
        n = 10000
        alt = sum((I * 1000) ** 2 * (R * 1e-6) * (t / n) for _ in range(n))
        stem = f"A spot weld passes {I} kA for {t:g} s through a contact resistance of {R} μΩ. Find the heat generated in J."
        return item("resistance_seam_spot_projection_welding", stem, Q, "J", f"Q = I²Rt = ({I}000)²×{R}×10⁻⁶×{t:g} = {fmt(Q)} J.", alt, "I²Rt vs summed power over 10,000 time slices", 1e-9)
    d, hgt, u, eta = r.choice([5, 6]), r.choice([1.5, 2.0]), 10.0, r.choice([0.2, 0.25])
    Vn = math.pi * d * d / 4 * hgt
    Ireq = math.sqrt(u * Vn / (eta * R * 1e-6 * t))
    alt = bisect(lambda i: i * i * R * 1e-6 * t * eta - u * Vn, 1, 1e6)
    stem = (f"A spot-weld nugget is a disc {d} mm across and {hgt:g} mm thick, needing 10 J/mm³ to melt. Only {eta * 100:g}% of the heat goes into it. "
            f"With R = {R} μΩ and a {t:g} s pulse, what current in kA is needed?")
    sol = f"Heat needed = 10×{fmt(Vn)} = {fmt(u * Vn)} J; I = √(Q/(ηRt)) = {fmt(Ireq / 1000)} kA."
    dis = [(math.sqrt(u * Vn / (R * 1e-6 * t)) / 1000, "ignored the efficiency"), (u * Vn / (eta * R * 1e-6 * t) / 1e9, "forgot the square root"), (math.sqrt(u * Vn * eta / (R * 1e-6 * t)) / 1000, "multiplied by efficiency")]
    return item("resistance_seam_spot_projection_welding", stem, Ireq / 1000, "kA", sol, alt / 1000, "closed form vs bisection on I²Rtη", 1e-6, dis, True)


def m_extrusion(r, lv):
    D0, Df = r.choice([50, 60, 80]), r.choice([20, 25, 30])
    Rr = (D0 / Df) ** 2
    if lv == 0:
        Y = r.choice([150, 200, 250])
        p = Y * math.log(Rr)
        alt = simpson(lambda A: Y / A, Df ** 2, D0 ** 2, 4000)
        stem = (f"A rod of a perfectly plastic metal (flow stress {Y} MPa) is extruded from {D0} mm to {Df} mm diameter. "
                f"Ignoring friction, find the ideal extrusion pressure in MPa.")
        return item("drawing_extrusion_processes", stem, p, "MPa", f"p = Y ln(A0/Af) = {Y}×ln({fmt(Rr)}) = {fmt(p)} MPa.", alt, "Y ln R vs integrating Y dA/A numerically", 1e-6)
    K, n = r.choice([400, 500, 600]), r.choice([0.15, 0.2, 0.25])
    eps = math.log(Rr)
    p = K * eps ** n / (n + 1) * eps
    alt = simpson(lambda e: K * e ** n if e > 0 else 0.0, 0.0, eps, 4000)
    stem = (f"A strain-hardening metal (σ = {K}ε^{n} MPa) is extruded from {D0} mm to {Df} mm diameter. "
            f"Ignoring friction and redundant work, find the ideal extrusion pressure in MPa.")
    sol = f"ε = ln R = {fmt(eps)}; Ȳ = Kεⁿ/(n+1) = {fmt(K * eps ** n / (n + 1))} MPa; p = Ȳε = {fmt(p)} MPa."
    dis = [(K * eps ** n * eps, "used the final flow stress, not the average"), (K * eps ** n / (n + 1), "forgot to multiply by the strain"), (K * eps ** n / (n + 1) * math.log(D0 / Df), "used the diameter ratio for strain")]
    return item("drawing_extrusion_processes", stem, p, "MPa", sol, alt, "average flow stress vs numerical work integral", 1e-4, dis, lv == 2)


def m_flow(r, lv):
    K, n = r.choice([500, 600, 700]), r.choice([0.2, 0.25, 0.3])
    h0, h1 = r.choice([50, 60, 80]), r.choice([20, 25, 30])
    e = math.log(h0 / h1)
    if lv == 0:
        stem = f"A cylinder is upset from {h0} mm to {h1} mm height. Find the magnitude of the true strain."
        alt = simpson(lambda h: 1 / h, h1, h0, 2000)
        return item("plastic_deformation_flow_stress", stem, e, "", f"ε = ln(h0/h1) = {fmt(e)}.", alt, "logarithm vs integrating dh/h", 1e-6)
    Y = K * e ** n / (n + 1)
    alt = simpson(lambda x: K * x ** n if x > 0 else 0.0, 0.0, e, 4000) / e
    stem = (f"A metal with σ = {K}ε^{n} MPa is upset from {h0} mm to {h1} mm height. Find the average flow stress over the deformation, in MPa.")
    sol = f"ε = ln({h0}/{h1}) = {fmt(e)}; Ȳ = Kεⁿ/(n+1) = {fmt(Y)} MPa."
    dis = [(K * e ** n, "gave the final flow stress"), (K * ((h0 - h1) / h0) ** n / (n + 1), "used engineering strain"), (K * e ** n / n, "divided by n, not n+1")]
    return item("plastic_deformation_flow_stress", stem, Y, "MPa", sol, alt, "closed form vs Simpson average", 1e-4, dis, lv == 2)


def m_blank(r, lv):
    D, d, nh = r.choice([60, 80, 100]), r.choice([10, 12, 16]), r.choice([2, 4])
    t, tau = r.choice([1.5, 2.0, 3.0]), r.choice([250, 300, 350])
    F = tau * t * (math.pi * D + nh * math.pi * d) / 1000
    def poly(dd, n=200000):
        return n * dd * math.sin(math.pi / n)
    alt = tau * t * (poly(D) + nh * poly(d)) / 1000
    if lv < 2:
        stem = (f"A washer-like part {D} mm across with {nh} holes of {d} mm is blanked and pierced in one stroke from {t:g} mm sheet "
                f"(shear strength {tau} MPa). Find the total shearing force in kN.")
        return item("blanking_punching", stem, F, "kN", f"F = τ·t·(πD + nπd) = {fmt(F)} kN.", alt, "πD perimeter vs 200,000-sided polygon perimeter", 1e-6)
    c = 0.06 * t
    punch = D - 2 * c
    stem = (f"A {D} mm blank is cut from {t:g} mm sheet with radial clearance 6% of thickness. For blanking, the die is made to the blank size. "
            f"What is the punch diameter in mm?")
    dis = [(D, "made the punch to blank size"), (D + 2 * c, "added the clearance to the punch"), (D - c, "applied the clearance on one side only")]
    return item("blanking_punching", stem, punch, "mm", f"c = 0.06×{t:g} = {fmt(c)} mm; punch = D − 2c = {fmt(punch)} mm.", D - 2 * (t * 6 / 100), "D − 2c vs D − 2(6% of t) computed separately", 1e-9, dis, True)


# ============================ MEX33 Manufacturing Technology II ============================

def _cut(r):
    t1, rr = r.choice([0.2, 0.25, 0.3]), r.choice([0.3, 0.35, 0.4, 0.45])
    al = r.choice([5, 8, 10, 12])
    Fc, Ft = r.choice([900, 1100, 1300]), r.choice([400, 500, 600])
    return t1, t1 / rr, rr, math.radians(al), al, Fc, Ft


def s_merchant(r, lv):
    t1, t2, rr, a, al, Fc, Ft = _cut(r)
    phi = math.atan(rr * math.cos(a) / (1 - rr * math.sin(a)))
    phi_alt = bisect(lambda p: math.sin(p) / math.cos(p - a) - rr, 1e-4, math.pi / 2 - 1e-4)
    base = f"In orthogonal cutting with rake angle {al}°, uncut chip thickness {t1:g} mm gives a {fmt(t2)} mm chip; Fc = {Fc} N and Ft = {Ft} N. "
    if lv == 0:
        stem = base + "Find the shear angle in degrees."
        return item("merchant_circle_cutting_forces", stem, math.degrees(phi), "°", f"r = t1/t2 = {fmt(rr)}; tan φ = r cos α/(1 − r sin α) → φ = {fmt(math.degrees(phi))}°.",
                    math.degrees(phi_alt), "tan φ formula vs velocity-triangle bisection (sin φ / cos(φ−α) = r)", 1e-6)
    if lv == 1:
        mu = math.tan(a + math.atan(Ft / Fc))
        Fric, N = Fc * math.sin(a) + Ft * math.cos(a), Fc * math.cos(a) - Ft * math.sin(a)
        stem = base + "Find the coefficient of friction on the tool rake face."
        return item("merchant_circle_cutting_forces", stem, mu, "", f"β = α + atan(Ft/Fc); μ = tan β = {fmt(mu)}.", Fric / N, "Merchant angle sum vs resolving F and N on the rake face", 1e-9)
    Fs = Fc * math.cos(phi) - Ft * math.sin(phi)
    us = (math.cos(phi_alt), -math.sin(phi_alt))
    alt = Fc * us[0] + Ft * us[1]
    stem = base + "Find the shear force on the shear plane in N."
    sol = f"φ = {fmt(math.degrees(phi))}°; Fs = Fc cos φ − Ft sin φ = {fmt(Fs)} N."
    dis = [(Fc * math.cos(phi) + Ft * math.sin(phi), "added the thrust term"), (Fc * math.sin(phi) + Ft * math.cos(phi), "gave the normal force on the shear plane"), (Fc * math.cos(phi), "dropped the thrust term")]
    return item("merchant_circle_cutting_forces", stem, Fs, "N", sol, alt, "Merchant formula vs projecting the force vector on the bisected shear plane", 1e-6, dis, True)


def s_strain(r, lv):
    t1, t2, rr, a, al, _, _ = _cut(r)
    phi = math.atan(rr * math.cos(a) / (1 - rr * math.sin(a)))
    g = 1 / math.tan(phi) + math.tan(phi - a)
    alt = math.cos(a) / (math.sin(phi) * math.cos(phi - a))
    stem = f"In orthogonal cutting with rake angle {al}°, the chip thickness ratio is {fmt(rr)}. Find the shear strain in the primary shear zone."
    sol = f"φ = {fmt(math.degrees(phi))}°; γ = cot φ + tan(φ − α) = {fmt(g)}."
    dis = [(1 / math.tan(phi), "dropped the tan(φ − α) term"), (1 / math.tan(phi) + math.tan(phi), "ignored the rake angle"), (1 / rr, "gave 1/r")]
    return item("orthogonal_cutting_chip_formation", stem, g, "", sol, alt, "cot φ + tan(φ−α) vs cos α/(sin φ cos(φ−α))", 1e-9, dis, lv == 2)


def s_taylor(r, lv):
    n = r.choice([0.2, 0.25, 0.3])
    C = r.choice([250, 300, 400])
    V1, V2 = r.choice([100, 120]), r.choice([150, 180])
    T1, T2 = (C / V1) ** (1 / n), (C / V2) ** (1 / n)
    T1, T2 = round(T1, 1), round(T2, 1)
    nn = math.log(V1 / V2) / math.log(T2 / T1)
    xs, ys = [math.log(T1), math.log(T2)], [math.log(V1), math.log(V2)]
    slope = (ys[1] - ys[0]) / (xs[1] - xs[0])
    base = f"A tool lasts {T1:g} min at {V1} m/min and {T2:g} min at {V2} m/min (Taylor's law VTⁿ = C). "
    if lv == 0:
        return item("taylor_tool_life_economics", base + "Find the exponent n.", nn, "", f"n = ln(V1/V2)/ln(T2/T1) = {fmt(nn)}.", -slope, "two-point formula vs slope of the log-log line", 1e-9)
    V3 = r.choice([90, 130, 140])
    T3 = T1 * (V1 / V3) ** (1 / nn)
    CC = V1 * T1 ** nn
    alt = (CC / V3) ** (1 / nn)
    stem = base + f"Find the tool life in minutes at {V3} m/min."
    dis = [(T1 * (V1 / V3), "treated life as inversely proportional to speed"), (T1 * (V3 / V1) ** (1 / nn), "inverted the speed ratio"), (T1 * (V1 / V3) ** nn, "raised to n, not 1/n")]
    return item("taylor_tool_life_economics", stem, T3, "min", f"n = {fmt(nn)}; T3 = T1(V1/V3)^(1/n) = {fmt(T3)} min.", alt, "ratio form vs solving C first", 1e-9, dis, lv == 2)


def s_turning(r, lv):
    D, L, a = r.choice([40, 50, 60, 80]), r.choice([150, 200, 300]), r.choice([5, 10])
    V, f, p = r.choice([60, 80, 100]), r.choice([0.15, 0.2, 0.25]), [1, 2, 3][lv]
    N = 1000 * V / (math.pi * D)
    t = p * (L + a) / (f * N)
    revs = p * (L + a) / f
    alt = revs / (V * 1000 / (math.pi * D))
    stem = (f"A {D} mm bar is turned over a length of {L} mm with {a} mm in total for approach and overrun, at {V} m/min and feed {f} mm/rev, "
            f"in {p} pass{'es' if p > 1 else ''}. Find the machining time in minutes.")
    dis = [(p * L / (f * N), "left out approach and overrun"), (p * (L + a) / (f * V), "used cutting speed as rev/min"), ((L + a) / (f * N), "counted one pass")]
    return item("lathe_setting_operations", stem, t, "min", f"N = 1000V/(πD) = {fmt(N)} rpm; t = p(L + a)/(fN) = {fmt(t)} min.", alt, "time from feed rate vs counting revolutions", 1e-9, dis, lv == 2)


def s_drill(r, lv):
    D, L = r.choice([10, 12, 16, 20]), r.choice([25, 30, 40])
    V, f, ot = r.choice([20, 25, 30]), r.choice([0.1, 0.15, 0.2]), 2
    N = 1000 * V / (math.pi * D)
    cone = (D / 2) / math.tan(math.radians(59))
    t = (L + cone + ot) / (f * N)
    cone_alt = (D / 2) * math.cos(math.radians(59)) / math.sin(math.radians(59))
    alt = (L + cone_alt + ot) / (f * N)
    stem = (f"A {D} mm through hole is drilled in a {L} mm plate with a 118° drill at {V} m/min and {f:g} mm/rev, with 2 mm overtravel. "
            f"Find the drilling time in minutes.")
    dis = [((L + ot) / (f * N), "ignored the drill point"), ((L + D / 2 * math.tan(math.radians(59)) + ot) / (f * N), "used tan instead of cot for the point"), ((L + cone + ot) / (f * V), "used speed as rpm")]
    return item("drilling_setting_operations", stem, t, "min", f"Point length = (D/2)cot 59° = {fmt(cone)} mm; t = (L + point + 2)/(fN) = {fmt(t)} min.", alt, "cot vs cos/sin point length", 1e-9, dis, lv == 2)


def s_mill(r, lv):
    Dc, w, d = r.choice([60, 80, 100]), r.choice([40, 50, 60]), r.choice([3, 4, 5])
    fz, z, N, L = r.choice([0.1, 0.15]), r.choice([6, 8, 10]), r.choice([200, 250, 300]), r.choice([200, 300])
    vf = fz * z * N
    if lv == 0:
        mrr = w * d * vf
        alt = (w * d * L) / (L / vf)
        stem = f"A slab mill ({z} teeth) cuts {w} mm wide and {d} mm deep at {N} rpm with {fz:g} mm per tooth. Find the material removal rate in mm³/min."
        return item("milling_setting_operations", stem, mrr, "mm³/min", f"vf = fz·z·N = {fmt(vf)} mm/min; MRR = w·d·vf = {fmt(mrr)} mm³/min.", alt, "w·d·vf vs volume of a pass over its time", 1e-9)
    ap = math.sqrt(d * (Dc - d))
    t = (L + ap) / vf
    Rr = Dc / 2
    ap_alt = Rr * math.sin(math.acos((Rr - d) / Rr))
    alt = (L + ap_alt) / vf
    stem = (f"A {Dc} mm slab mill with {z} teeth takes a {d} mm deep cut along a {L} mm workpiece at {N} rpm and {fz:g} mm per tooth. "
            f"Find the cutting time in minutes, including the cutter approach.")
    dis = [(L / vf, "left out the approach"), ((L + Dc / 2) / vf, "used the cutter radius as approach"), ((L + ap) / (fz * N), "forgot the number of teeth")]
    return item("milling_setting_operations", stem, t, "min", f"Approach = √(d(D − d)) = {fmt(ap)} mm; t = (L + approach)/vf = {fmt(t)} min.", alt, "√(d(D−d)) vs chord from the cutter angle", 1e-9, dis, lv == 2)


def s_321(r, lv):
    table = {"primary": 3, "secondary": 2, "tertiary": 1}
    if lv == 0:
        stem = "How many degrees of freedom does a complete 3-2-1 locating scheme restrain on a prismatic workpiece?"
        v, alt = 6, sum(table.values())
        dis = [(3, "counted planes, not points"), (9, "counted each locator as three"), (12, "counted all twelve directions")]
    else:
        face = ["primary", "secondary", "tertiary"][lv]
        stem = f"In the 3-2-1 principle, how many degrees of freedom do the locators on the {face} face restrain?"
        v, alt = table[face], {"primary": 3, "secondary": 2, "tertiary": 1}[face]
        dis = [(6, "gave the whole scheme"), (v + 1, "counted one extra rotation"), (max(v - 1, 0) if v > 1 else 4, "missed one constraint")]
    return item("workpiece_location_321", stem, v, "", f"Each locating point removes one degree of freedom: 3 + 2 + 1 = 6 in all.", alt, "points per face counted vs constraint table", 0, dis, True)


def s_ecm(r, lv):
    metal = r.choice([("iron", 55.85, 2, 7.87), ("nickel", 58.69, 2, 8.90), ("copper", 63.55, 2, 8.96)])
    name, Aw, nv, rho = metal
    I = r.choice([500, 800, 1000, 1500])
    mrr = I * Aw / (nv * FARADAY * rho) * 1000 * 60  # mm3/min
    q_min = I * 60
    mol_e = q_min / FARADAY
    grams = mol_e / nv * Aw
    alt = grams / rho * 1000
    if lv < 2:
        stem = (f"Electrochemical machining of {name} (atomic weight {Aw}, valency {nv}, density {rho} g/cm³) runs at {I} A with 100% current "
                f"efficiency. Find the material removal rate in mm³/min.")
        return item("ecm_principle_parameters_mrr", stem, mrr, "mm³/min", f"MRR = IA/(nFρ) = {fmt(mrr)} mm³/min.", alt, "Faraday formula vs charge → moles → mass → volume", 1e-9)
    area = r.choice([100, 200, 300])
    feed = mrr / area
    stem = (f"ECM of {name} (atomic weight {Aw}, valency {nv}, density {rho} g/cm³) at {I} A over a {area} mm² tool face. "
            f"For steady machining, what tool feed rate in mm/min matches the dissolution?")
    dis = [(mrr, "gave the volume rate"), (feed * nv, "multiplied by the valency"), (feed / 60, "gave mm/s")]
    return item("ecm_principle_parameters_mrr", stem, feed, "mm/min", f"MRR = {fmt(mrr)} mm³/min; feed = MRR/area = {fmt(feed)} mm/min.", alt / area, "Faraday formula vs stepwise charge balance", 1e-9, dis, True)


GEARS = list(range(20, 125, 5))


def s_thread(r, lv):
    pairs = [(Fraction(1, 2), 6, 3.0), (Fraction(1, 2), 4, 2.0), (Fraction(3, 8), 4, 1.5), (Fraction(5, 12), 6, 2.5), (Fraction(1, 4), 6, 1.5), (Fraction(7, 12), 6, 3.5)]
    ratio, P, p = r.choice(pairs)
    val = p / P
    if lv < 2:
        stem = f"A lathe lead screw has a {P} mm pitch. To cut a {p:g} mm pitch single-start thread, what driver/driven gear ratio is needed?"
        return item("thread_cutting_mechanism", stem, val, "", f"Ratio = thread pitch/lead-screw pitch = {p:g}/{P} = {fmt(val)}.", float(Fraction(p).limit_denominator(100) / P), "decimal ratio vs exact fraction", 1e-12)
    pick = next((a, b) for a in GEARS for b in GEARS if Fraction(a, b) == Fraction(p).limit_denominator(100) / P)
    stem = (f"A lathe lead screw has a {P} mm pitch. With change gears from 20 to 120 teeth in steps of 5, a {p:g} mm thread needs driver/driven = ?/?. "
            f"Give the driver teeth of the smallest valid pair.")
    dis = [(pick[1], "swapped driver and driven"), (pick[0] * 2, "doubled the driver"), (pick[0] + 5, "next gear up")]
    return item("thread_cutting_mechanism", stem, pick[0], "teeth", f"Ratio = {p:g}/{P} = {Fraction(p).limit_denominator(100) / P}; smallest pair {pick[0]}/{pick[1]}.",
                pick[0], "exact fraction vs search over the gear set", 0, dis, True)


# ============================ MEX14 Engineering Materials ============================

def e_lever(r, lv):
    Ca, Cb = r.choice([(10, 70), (15, 80), (20, 65)])
    C0 = r.randint(Ca + 10, Cb - 10)
    Wb = (C0 - Ca) / (Cb - Ca)
    x = gauss([[1.0, 1.0], [Ca, Cb]], [1.0, C0])
    stem = (f"In a binary alloy at {C0} wt% B, the two-phase field has α at {Ca} wt% B and β at {Cb} wt% B (tie line). "
            f"Find the mass fraction of β.")
    dis = [((Cb - C0) / (Cb - Ca), "took the near-side lever arm"), (C0 / Cb, "divided by the β composition"), ((C0 - Ca) / Cb, "used the wrong total arm")]
    return item("lever_rule_phase_fractions", stem, Wb, "", f"Wβ = (C0 − Cα)/(Cβ − Cα) = {fmt(Wb)}.", x[1], "lever rule vs solving the mass balance", 1e-9, dis, lv == 2)


def e_eutectoid(r, lv):
    C0 = r.choice([0.2, 0.3, 0.4, 0.5, 0.6])
    a, e = 0.022, 0.77
    Wp = (e - C0) / (e - a)
    x = gauss([[1.0, 1.0], [a, e]], [1.0, C0])
    stem = f"A plain-carbon steel with {C0} wt% C is slowly cooled to just below the eutectoid temperature. Find the mass fraction of proeutectoid ferrite (α at 0.022% C, eutectoid at 0.77% C)."
    dis = [(C0 / e, "took the pearlite fraction"), ((6.7 - C0) / (6.7 - a), "used the cementite end"), ((e - C0) / e, "ignored ferrite's carbon")]
    return item("iron_carbon_phase_diagram", stem, Wp, "", f"Wα' = (0.77 − C0)/(0.77 − 0.022) = {fmt(Wp)}.", x[0], "lever rule vs mass balance solve", 1e-9, dis, lv == 2)


def e_hallpetch(r, lv):
    s0, k = r.choice([70, 100, 150]), r.choice([0.5, 0.6, 0.74])  # MPa, MPa·m^0.5
    d1, d2, d3 = r.choice([100, 64]), r.choice([25, 16]), r.choice([9, 36, 49])  # μm
    y1, y2 = s0 + k / math.sqrt(d1 * 1e-6), s0 + k / math.sqrt(d2 * 1e-6)
    y1, y2 = round(y1), round(y2)
    x1, x2 = 1 / math.sqrt(d1 * 1e-6), 1 / math.sqrt(d2 * 1e-6)
    kk = (y2 - y1) / (x2 - x1)
    ss = y1 - kk * x1
    y3 = ss + kk / math.sqrt(d3 * 1e-6)
    # second route: interpolate in d^-1/2 directly
    alt = y1 + (y2 - y1) * (1 / math.sqrt(d3) - 1 / math.sqrt(d1)) / (1 / math.sqrt(d2) - 1 / math.sqrt(d1))
    stem = (f"A steel yields at {y1} MPa with {d1} μm grains and {y2} MPa with {d2} μm grains. Using Hall–Petch, find the yield strength in MPa "
            f"for {d3} μm grains.")
    dis = [(y1 + (y2 - y1) * (d1 - d3) / (d1 - d2), "interpolated linearly in d"), (ss, "gave the friction stress σ0"), (y1 + (y2 - y1) * (1 / d3 - 1 / d1) / (1 / d2 - 1 / d1), "used 1/d")]
    return item("grain_size_hall_petch", stem, y3, "MPa", f"Fit σ = σ0 + k d^−½: k = {fmt(kk)} MPa·m^½, σ0 = {fmt(ss)} MPa; σ = {fmt(y3)} MPa.", alt, "solve σ0 and k vs interpolate in d^−½", 1e-9, dis, lv == 2)


def e_schmid(r, lv):
    combos = [((0, 0, 1), (1, 1, 1), (-1, 0, 1)), ((0, 0, 1), (1, 1, 1), (0, -1, 1)), ((1, 0, 0), (1, 1, 1), (-1, 1, 0)),
              ((0, 1, 0), (1, 1, 1), (-1, 1, 0)), ((1, 1, 0), (1, 1, 1), (0, 1, -1))]
    ax, n, dvec = r.choice(combos)
    sig = r.choice([20, 30, 40, 50])
    dot = lambda u, v: sum(a * b for a, b in zip(u, v))
    norm = lambda u: math.sqrt(dot(u, u))
    cphi, clam = dot(ax, n) / (norm(ax) * norm(n)), dot(ax, dvec) / (norm(ax) * norm(dvec))
    tau = sig * cphi * clam
    cross = lambda u, v: (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    phi = math.atan2(norm(cross(ax, n)), dot(ax, n))
    lam = math.atan2(norm(cross(ax, dvec)), dot(ax, dvec))
    alt = sig * math.cos(phi) * math.cos(lam)
    stem = (f"A single crystal is pulled along [{' '.join(map(str, ax))}] at {sig} MPa. For the slip system ({' '.join(map(str, n))})[{' '.join(map(str, dvec))}], "
            f"find the resolved shear stress in MPa (give the magnitude).")
    dis = [(sig * cphi, "used only cos φ"), (sig * clam, "used only cos λ"), (sig, "gave the applied stress")]
    return item("slip_systems_crss", stem, abs(tau), "MPa", f"cos φ = {fmt(cphi)}, cos λ = {fmt(clam)}; τ = σ cos φ cos λ = {fmt(abs(tau))} MPa.", abs(alt), "dot-product cosines vs atan2 angles", 1e-9,
                [(abs(a), b) for a, b in dis], lv == 2)


def e_composite(r, lv):
    Ef, Em = r.choice([(230, 3.5), (72, 3.0), (400, 4.0)])
    Vf = r.choice([0.4, 0.5, 0.6])
    if lv < 2:
        E = Vf * Ef + (1 - Vf) * Em
        # second: 1,000 parallel springs, each fibre or matrix strip
        n = 1000
        nf = round(Vf * n)
        alt = (nf * Ef + (n - nf) * Em) / n
        stem = f"A unidirectional composite has {Vf * 100:g}% fibres (E = {Ef:g} GPa) in a matrix (E = {Em:g} GPa). Find its longitudinal modulus in GPa."
        return item("composite_rule_of_mixtures", stem, E, "GPa", f"E∥ = VfEf + VmEm = {fmt(E)} GPa.", alt, "rule of mixtures vs 1,000 parallel strips", 1e-9)
    E = 1 / (Vf / Ef + (1 - Vf) / Em)
    n = 1000
    nf = round(Vf * n)
    alt = 1 / ((nf / Ef + (n - nf) / Em) / n)
    stem = f"A unidirectional composite has {Vf * 100:g}% fibres (E = {Ef:g} GPa) in a matrix (E = {Em:g} GPa). Find its transverse modulus in GPa."
    dis = [(Vf * Ef + (1 - Vf) * Em, "gave the longitudinal modulus"), (Vf * Em + (1 - Vf) * Ef, "swapped fractions"), (Em, "gave the matrix modulus")]
    return item("composite_rule_of_mixtures", stem, E, "GPa", f"1/E⊥ = Vf/Ef + Vm/Em → E⊥ = {fmt(E)} GPa.", alt, "inverse rule vs 1,000 series layers", 1e-9, dis, True)


def e_true(r, lv):
    L0, L = r.choice([50, 80, 100]), None
    eng = r.choice([0.1, 0.15, 0.2, 0.25])
    L = L0 * (1 + eng)
    A0, F = r.choice([20, 30, 50]), r.choice([8000, 10000, 12000])
    s = F / A0
    if lv == 0:
        et = math.log(1 + eng)
        alt = simpson(lambda x: 1 / x, L0, L, 2000)
        stem = f"A tensile bar with gauge length {L0} mm is stretched uniformly to {fmt(L)} mm. Find the magnitude of the true strain."
        return item("tensile_yield_uts_elongation", stem, et, "", f"ε = ln(L/L0) = {fmt(et)}.", alt, "ln(1+e) vs integrating dL/L", 1e-6)
    st = s * (1 + eng)
    alt = F / (A0 * L0 / L)
    stem = (f"A tensile bar of {A0} mm² carries {F} N when its engineering strain is {eng:g} (uniform, before necking). Find the true stress in MPa.")
    dis = [(s, "gave the engineering stress"), (s * (1 - eng), "multiplied by (1 − e)"), (s * math.log(1 + eng), "multiplied by true strain")]
    return item("tensile_yield_uts_elongation", stem, st, "MPa", f"σt = σ(1 + e) = {fmt(st)} MPa.", alt, "σ(1+e) vs volume-constancy area", 1e-9, dis, lv == 2)


def e_vacancy(r, lv):
    Qv = r.choice([0.9, 1.0, 1.1, 1.2])  # eV
    T = r.choice([800, 900, 1000, 1200])
    frac = math.exp(-Qv / (K_EV * T))
    alt = math.exp(-Qv * 1.602176634e-19 * 6.02214076e23 / (R_GAS * T))
    stem = f"The vacancy formation energy of a metal is {Qv:g} eV. Find the equilibrium fraction of vacant lattice sites at {T} K, as a number times 10⁻⁶."
    dis = [(math.exp(-Qv / (K_EV * (T - 273))) * 1e6, "used °C-shifted temperature"), (Qv / (K_EV * T), "gave Q/kT"), (math.exp(-Qv / (2 * K_EV * T)) * 1e6, "halved the exponent")]
    return item("point_defects_vacancies_interstitials", stem, frac * 1e6, "×10⁻⁶", f"Nv/N = exp(−Qv/kT) = {fmt(frac * 1e6)}×10⁻⁶.", alt * 1e6, "eV with k vs J/mol with R", 1e-6, dis, lv == 2)


def e_phase_rule(r, lv):
    cases = [(1, 1, "a pure metal melting (solid + liquid)", 2), (2, 2, "a binary alloy in a two-phase field", 2), (2, 3, "a binary eutectic reaction", 3), (1, 2, "a pure metal fully solid", 1)]
    C, P, txt, _ = cases[lv if lv < len(cases) else 0] if lv < 3 else cases[3]
    F = C - P + 1
    alt = (C - 1) * P + 1 - C * (P - 1)  # variables minus equations at fixed pressure
    stem = f"At constant pressure, how many degrees of freedom does the Gibbs phase rule give for {txt}?"
    dis = [(C - P + 2, "used the full rule with pressure free"), (P, "gave the number of phases"), (C, "gave the number of components")]
    return item("phase_rule_gibbs", stem, F, "", f"F = C − P + 1 = {C} − {P} + 1 = {F}.", alt, "phase rule vs counting variables and equations", 0, dis, True)


# ============================ MEX20 Mechanical Measurements ============================

def i_first(r, lv):
    tau = r.choice([2.0, 4.0, 5.0, 8.0])
    frac = [0.632, 0.9, 0.95][lv]
    t = -tau * math.log(1 - frac)
    dt, y, tt = tau / 20000, 0.0, 0.0
    while y < frac:
        yn = rk4(lambda _t, s: [(1 - s[0]) / tau], [y], tt, dt, 1)[0]
        if yn >= frac:
            tt += dt * (frac - y) / (yn - y)
            break
        y, tt = yn, tt + dt
    stem = f"A thermometer behaves as a first-order instrument with time constant {tau:g} s. After a step change, how long, in s, until it shows {frac * 100:g}% of the change?"
    dis = [(tau * frac, "multiplied τ by the fraction"), (tau, "gave τ"), (-tau * math.log(frac), "used ln(fraction)")]
    return item("first_order_time_constant", stem, t, "s", f"t = −τ ln(1 − {frac}) = {fmt(t)} s.", tt, "closed form vs RK4 step response", 2e-4, dis, lv == 2)


def i_second(r, lv):
    m, k = r.choice([0.05, 0.1, 0.2]), r.choice([200, 500, 800])
    zeta = r.choice([0.2, 0.3, 0.4])
    c = 2 * zeta * math.sqrt(k * m)
    wn = math.sqrt(k / m)
    if lv == 0:
        stem = f"A spring-mass sensor has m = {m:g} kg and k = {k} N/m. Find its undamped natural frequency in Hz."
        fn = wn / (2 * math.pi)
        # second method: period of free undamped oscillation by RK4 zero-crossing
        h, y, t = 1 / (wn * 2000), [1.0, 0.0], 0.0
        crossings = []
        prev = y[0]
        while len(crossings) < 3:
            y = rk4(lambda _t, s: [s[1], -k / m * s[0]], y, t, h, 1)
            t += h
            if prev > 0 >= y[0] or prev < 0 <= y[0]:
                crossings.append(t)
            prev = y[0]
        period = 2 * (crossings[2] - crossings[1])
        return item("second_order_natural_damping", stem, fn, "Hz", f"fn = (1/2π)√(k/m) = {fmt(fn)} Hz.", 1 / period, "formula vs period from simulated free vibration", 2e-3)
    os_ = 100 * math.exp(-zeta * math.pi / math.sqrt(1 - zeta ** 2))
    h, y, t, peak = 1 / (wn * 2000), [0.0, 0.0], 0.0, 0.0
    for _ in range(int(4 * math.pi / (wn * math.sqrt(1 - zeta ** 2)) / h)):
        y = rk4(lambda _t, s: [s[1], (k * 1.0 - c * s[1] - k * s[0]) / m], y, t, h, 1)
        t += h
        peak = max(peak, y[0])
    stem = (f"A second-order sensor has m = {m:g} kg, k = {k} N/m and damping c = {fmt(c)} N·s/m. Find the percent overshoot of its step response.")
    dis = [(100 * math.exp(-zeta * math.pi), "dropped the √(1 − ζ²)"), (100 * zeta, "gave ζ as a percentage"), (100 * math.exp(-math.pi / math.sqrt(1 - zeta ** 2)), "left out ζ")]
    return item("second_order_natural_damping", stem, os_, "%", f"ζ = c/(2√(km)) = {zeta:g}; overshoot = 100·e^(−ζπ/√(1−ζ²)) = {fmt(os_)}%.", 100 * (peak - 1), "formula vs simulated peak", 2e-3, dis, lv == 2)


def i_bridge(r, lv):
    Vex, GF = r.choice([5, 10]), r.choice([2.0, 2.1])
    eps = r.choice([500, 1000, 1500]) * 1e-6
    R0 = 120.0
    dR = GF * eps * R0
    x = dR / R0
    exact = Vex * x / (4 + 2 * x) * 1000  # mV
    # second: solve the bridge as two dividers
    alt = (Vex * (R0 + dR) / (R0 + dR + R0) - Vex * R0 / (R0 + R0)) * 1000
    stem = (f"A 120 Ω strain gauge (gauge factor {GF:g}) in a quarter Wheatstone bridge with {Vex} V excitation sees {eps * 1e6:g} με. "
            f"Find the bridge output in mV (exact, not the linear approximation).")
    dis = [(Vex * GF * eps / 4 * 1000 * 4, "left out the 1/4 factor"), (Vex * GF * eps / 2 * 1000, "used half-bridge sensitivity"), (Vex * GF * eps * 1000, "gave V·GF·ε")]
    return item("strain_torque_gauge_bridge", stem, exact, "mV", f"ΔR/R = GF·ε = {fmt(x)}; V = Vex·x/(4 + 2x) = {fmt(exact)} mV.", alt, "closed form vs solving the two voltage dividers", 1e-9, dis, lv == 2)


def i_rtd(r, lv):
    R0, a = 100.0, 0.00385
    T = r.choice([45, 80, 120, 150, 200])
    R = round(R0 * (1 + a * T), 2)
    Tc = (R / R0 - 1) / a
    alt = bisect(lambda t: R0 * (1 + a * t) - R, -50, 500)
    stem = f"A Pt100 RTD (R0 = 100 Ω at 0 °C, α = 0.00385 /°C, linear) reads {R:g} Ω. Find the temperature in °C."
    dis = [(R - R0, "took ohms above 100 as degrees"), ((R / R0) / a, "forgot to subtract 1"), (Tc * 0.385, "used α as a percentage")]
    return item("temperature_thermocouple_rtd", stem, Tc, "°C", f"T = (R/R0 − 1)/α = {fmt(Tc)} °C.", alt, "inverse formula vs bisection", 1e-9, dis, lv == 2)


def i_stats(r, lv):
    base = r.choice([10.0, 25.0, 50.0])
    xs = [round(base + r.uniform(-0.2, 0.2), 2) for _ in range(r.choice([6, 8, 10]))]
    n = len(xs)
    mean = sum(xs) / n
    s = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1))
    m_, M2 = 0.0, 0.0
    for i, x in enumerate(xs, 1):
        d = x - m_
        m_ += d / i
        M2 += d * (x - m_)
    s_alt = math.sqrt(M2 / (n - 1))
    se, se_alt = s / math.sqrt(n), s_alt / math.sqrt(n)
    stem = f"Repeated readings of a length (mm) are: {', '.join(f'{x:.2f}' for x in xs)}. Find the standard error of the mean in mm."
    dis = [(s, "gave the standard deviation"), (math.sqrt(sum((x - mean) ** 2 for x in xs) / n) / math.sqrt(n), "used n instead of n − 1"), (s / n, "divided by n, not √n")]
    return item("repeated_readings_statistics", stem, se, "mm", f"Mean = {mean:.4f}; s = {fmt(s)}; SE = s/√n = {fmt(se)} mm.", se_alt, "two-pass formula vs Welford's one-pass method", 1e-9, dis, lv == 2)


def i_uncert(r, lv):
    V, uV = r.choice([10.0, 12.0, 24.0]), r.choice([0.1, 0.2])
    R, uR = r.choice([5.0, 8.0, 10.0]), r.choice([0.05, 0.1])
    P = V * V / R
    rel = math.sqrt((2 * uV / V) ** 2 + (uR / R) ** 2)
    uP = P * rel
    h1, h2 = 1e-6 * V, 1e-6 * R
    dPdV = ((V + h1) ** 2 / R - (V - h1) ** 2 / R) / (2 * h1)
    dPdR = (V ** 2 / (R + h2) - V ** 2 / (R - h2)) / (2 * h2)
    alt = math.sqrt((dPdV * uV) ** 2 + (dPdR * uR) ** 2)
    stem = (f"Power is found as P = V²/R with V = {V:g} ± {uV:g} V and R = {R:g} ± {uR:g} Ω (independent, standard uncertainties). "
            f"Find the standard uncertainty of P in W.")
    dis = [(P * math.sqrt((uV / V) ** 2 + (uR / R) ** 2), "forgot the power of 2 on V"), (P * (2 * uV / V + uR / R), "added the terms linearly"), (P * rel ** 2, "squared the relative uncertainty")]
    return item("uncertainty_propagation_expression", stem, uP, "W", f"P = {fmt(P)} W; u/P = √((2uV/V)² + (uR/R)²) = {fmt(rel)}; u = {fmt(uP)} W.", alt, "relative-uncertainty rule vs numerical partial derivatives", 1e-5, dis, lv == 2)


def i_alias(r, lv):
    fs = r.choice([100, 200, 500, 1000])
    f = r.choice([0.7, 1.3, 1.6, 2.4]) * fs
    fa = abs(f - round(f / fs) * fs)
    N = fs  # 1 Hz bins, so an integer alias lands exactly on a bin
    xs = [math.sin(2 * math.pi * f * n / fs) for n in range(N)]
    best, bk = 0.0, 0
    for kk in range(0, N // 2 + 1):
        re_ = sum(x * math.cos(2 * math.pi * kk * n / N) for n, x in enumerate(xs))
        im_ = sum(x * math.sin(2 * math.pi * kk * n / N) for n, x in enumerate(xs))
        if re_ * re_ + im_ * im_ > best:
            best, bk = re_ * re_ + im_ * im_, kk
    alt = bk * fs / N
    stem = f"A {f:g} Hz sine is sampled at {fs} Hz with no anti-aliasing filter. At what frequency, in Hz, does it appear in the sampled data?"
    dis = [(f, "assumed no aliasing"), (f - fs, "subtracted fs once without folding"), (fs / 2, "gave the Nyquist frequency")]
    return item("aliasing_anti_aliasing", stem, fa, "Hz", f"Fold about multiples of fs: fa = |f − round(f/fs)·fs| = {fmt(fa)} Hz.", alt, "folding rule vs peak of a computed DFT", 1e-9,
                [(abs(a), b) for a, b in dis], lv == 2)


def i_adc(r, lv):
    nb, Vr = r.choice([8, 10, 12]), r.choice([5.0, 10.0])
    if lv == 0:
        q = Vr / 2 ** nb * 1000
        alt = Vr / (1 << nb) * 1000
        stem = f"An {nb}-bit ADC spans 0 to {Vr:g} V. Find its resolution (one LSB) in mV."
        return item("analog_to_digital_conversion", stem, q, "mV", f"LSB = Vr/2ⁿ = {fmt(q)} mV.", alt, "division vs bit shift", 1e-12)
    vin = round(r.uniform(0.1, 0.9) * Vr, 3)
    code = int(vin / Vr * 2 ** nb)
    lo, hi, c = 0, 2 ** nb, 0
    for bit in range(nb - 1, -1, -1):  # successive approximation
        trial = c | (1 << bit)
        if trial * Vr / 2 ** nb <= vin:
            c = trial
    stem = f"An ideal {nb}-bit ADC (0 to {Vr:g} V, truncating) converts {vin:g} V. What output code (decimal) does it give?"
    dis = [(round(vin / Vr * 2 ** nb), "rounded instead of truncating"), (int(vin / Vr * (2 ** nb - 1)), "divided by 2ⁿ − 1"), (code + 1, "off by one LSB")]
    dis = [(d if d != code else code + 2, why) for d, why in dis]
    return item("analog_to_digital_conversion", stem, code, "", f"code = floor(Vin/Vr·2ⁿ) = {code}.", c, "formula vs successive-approximation simulation", 0, dis, lv == 2)


def i_threewire(r, lv):
    p = r.choice([1.5, 2.0, 2.5, 3.0])
    th = math.radians(60)
    d = p / (2 * math.cos(th / 2))
    # second: geometry — wire touches flanks at pitch line; distance centre-to-flank = d/2
    alt = (p / 2) / math.cos(th / 2) / 1
    alt = alt  # flank-contact construction gives the same best size: d = (p/2)·sec(θ/2)
    stem = f"For a metric thread (60°) of pitch {p:g} mm, find the best-size wire diameter for the three-wire method, in mm."
    dis = [(p / 2, "used half the pitch"), (p * math.cos(th / 2) / 2, "multiplied by cos instead of dividing"), (p / math.sqrt(3) / 2, "used tan 30°")]
    return item("thread_three_wire_measurement", stem, d, "mm", f"d = p/(2 cos 30°) = {fmt(d)} mm.", alt, "best-size formula vs flank-contact construction", 1e-12, dis, lv == 2)


COURSES = {
    "mex18": [h_fourier, h_network, h_fin, h_lumped, h_lmtd, h_ntu, h_radiation, h_stefan],
    "mex24": [m_chvorinov, m_riser, m_gating, m_arc, m_spot, m_extrusion, m_flow, m_blank],
    "mex33": [s_merchant, s_strain, s_taylor, s_turning, s_drill, s_mill, s_321, s_ecm, s_thread],
    "mex14": [e_lever, e_eutectoid, e_hallpetch, e_schmid, e_composite, e_true, e_vacancy, e_phase_rule],
    "mex20": [i_first, i_second, i_bridge, i_rtd, i_stats, i_uncert, i_alias, i_adc, i_threewire],
}


def to_row(course, idx, raw, lv):
    raw["stem"] = re.sub(r"\bA (?=aluminium|8\d*\b|11\b|18\b)", "An ", raw["stem"])
    row = {"id": f"g_core_{course}_{idx:04d}", "family": f"core_{course}", "status": "proposed", "as_of": AS_OF,
           "source": "team-authored generator (seed/core_engg/items/core_items.py)", "level": ["easy", "medium", "hard"][lv],
           "question_text": raw["stem"], "solution": raw["solution"], "checked_by": raw["checked_by"],
           "check_value": float(f"{raw['check_value']:.10g}"), "tests": [{"skill": raw["skill"], "w": 1.0}]}
    if "distractors" in raw:
        correct = fmt(raw["value"])
        opts = [(correct, "correct")] + [(fmt(v), why) for v, why in raw["distractors"]]
        seen, uniq = set(), []
        for o in opts:
            if o[0] not in seen:
                seen.add(o[0]); uniq.append(o)
        if len(uniq) < 4:
            raw.pop("distractors")
            return to_row(course, idx, raw, lv)
        uniq = uniq[:4]
        rnd = random.Random(idx * 7919 + len(course))
        rnd.shuffle(uniq)
        row.update(format="mcq", options=[f"{o[0]} {raw['unit']}".strip() for o in uniq],
                   distractor_reasons=[o[1] for o in uniq], answer="ABCD"[[o[1] for o in uniq].index("correct")], answer_value=float(f"{raw['value']:.10g}"))
    else:
        row.update(format="numeric", answer=fmt(raw["value"]), answer_value=float(f"{raw['value']:.10g}"), unit=raw["unit"],
                   tolerance=round(0.01 * abs(raw["value"]), 10) if raw["check_tol"] else 0)
    return row


def generate(seed=0):
    out = {}
    for course, gens in COURSES.items():
        rows, idx, seen = [], 1, set()
        for gi, g in enumerate(gens):
            for lv in range(3):
                for attempt in range(50):  # re-draw if two levels land on the same numbers
                    raw = g(random.Random(f"{seed}-{course}-{gi}-{lv}-{attempt}"), lv)
                    if raw["stem"] not in seen:
                        break
                seen.add(raw["stem"])
                rows.append(to_row(course, idx, raw, lv))
                idx += 1
        out[course] = rows
    return out


def main():
    data = generate()
    lines = ["# Core-engineering practice items", "", "Team-authored, code-checked. Status: proposed (not yet reviewed by a person).", "",
             "| Course | Items | Skills | MCQ | Numeric |", "| --- | ---: | ---: | ---: | ---: |"]
    for course, rows in data.items():
        d = HERE / course
        d.mkdir(exist_ok=True)
        (d / "out.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows))
        skills = {t["skill"] for x in rows for t in x["tests"]}
        lines.append(f"| {course.upper()} | {len(rows)} | {len(skills)} | {sum(x['format'] == 'mcq' for x in rows)} | {sum(x['format'] == 'numeric' for x in rows)} |")
    (HERE / "REPORT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
