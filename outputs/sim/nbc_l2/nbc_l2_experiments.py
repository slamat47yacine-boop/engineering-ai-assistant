import json
import numpy as np

# ==============================================================================
# 1. BENCHMARK PLANT: DC Motor (RK4 integration, same as NBC_paper.pdf)
# ==============================================================================
R_NOM, L_NOM = 1.2, 2e-3
Ke_NOM = Kt_NOM = 0.1
J_NOM, b_NOM = 5e-3, 2e-3
U_MAX = 24.0
T_s = 0.0005
T_end = 3.0
t = np.arange(0, T_end, T_s)
N = len(t)
r_ref = 50.0  # rad/s
t_d = 1.5     # load step time (s)

def dc_deriv(x, u, TL, p):
    i, w = x
    di = (u - p["R"] * i - p["Ke"] * w) / p["L"]
    dw = (p["Kt"] * i - p["b"] * w - TL) / p["J"]
    return np.array([di, dw])

def rk4_step(x, u, TL, dt, p):
    k1 = dc_deriv(x, u, TL, p)
    k2 = dc_deriv(x + 0.5 * dt * k1, u, TL, p)
    k3 = dc_deriv(x + 0.5 * dt * k2, u, TL, p)
    k4 = dc_deriv(x + dt * k3, u, TL, p)
    return x + (dt / 6.0) * (k1 + 2*k2 + 2*k3 + k4)

def activate_sigma1(val, sigma1):
    if sigma1 == "linear":
        return float(np.clip(val, -2.0, 2.0))
    elif sigma1 == "tanh":
        return float(np.tanh(val))
    elif sigma1 == "exp":
        return float(np.exp(np.clip(val, -2.0, 1.0)) - 1.0)
    raise ValueError(f"Unknown sigma1: {sigma1}")

# ==============================================================================
# 2. SINGLE SIMULATION (NBC L2 with zeta(z) gate & frozen W_fix)
# ==============================================================================
def simulate_nbc_l2(coupling="mult", sigma1="tanh", eta_1=1e-4, plant=None, noise_std=0.0, seed=0):
    if plant is None:
        plant = {"R": R_NOM, "L": L_NOM, "Ke": Ke_NOM, "Kt": Kt_NOM, "J": J_NOM, "b": b_NOM}
    rng = np.random.default_rng(seed)

    tau_f = 0.01
    alpha_d = tau_f / (tau_f + T_s)
    beta_d = 1.0 / (tau_f + T_s)
    delta = 1e-8
    eps = 0.01 * r_ref / 0.3

    w = np.array([38.01, 0.4032, 0.06971], dtype=float)
    b_bias = 0.0
    K = np.sum(np.abs(w)) / U_MAX
    eta_w = np.array([0.002056, 0.03493, 3.944e-5])
    eta_b = 325.9

    # Layer 1 weights: W_var (trainable) and W_fix (STRICTLY FROZEN)
    W_var = np.array([0.0], dtype=float)
    W_fix = np.array([1.0], dtype=float)
    W_fix_init = W_fix.copy()

    x = np.array([0.0, 0.0])
    e_prev = x_I = x_D = 0.0
    y_hist = np.zeros(N)
    u_hist = np.zeros(N)
    wfix_max_drift = 0.0
    failed = False

    for k in range(N):
        TL = 0.3 if t[k] >= t_d else 0.0
        y_meas = x[1] + (rng.normal(0.0, noise_std) if noise_std > 0 else 0.0)
        e = r_ref - y_meas

        x_P = e
        x_I = x_I + 0.5 * T_s * (e + e_prev)
        x_D = alpha_d * x_D + beta_d * (e - e_prev)
        phi = np.array([x_P, x_I, x_D])

        # Layer 1 scalar output Z1 = W_var * v + W_fix * c
        v_adj = e / r_ref
        c_fix = 1.0
        raw_l1 = W_var[0] * v_adj + W_fix[0] * c_fix
        h1 = activate_sigma1(raw_l1, sigma1)

        w_bar = w / (np.sum(np.abs(w)) + delta)
        base_pid = float(np.dot(w_bar, phi))

        if coupling == "mult":
            mod = 0.5 + 0.5 * h1
            z2 = K * (mod * base_pid + b_bias)
            dz2_dh1 = K * base_pid * 0.5
        elif coupling == "add":
            z2 = K * (base_pid + 0.1 * h1 + b_bias)
            dz2_dh1 = K * 0.1
        else:
            raise ValueError(f"Unknown coupling: {coupling}")

        # Sensitivity gate zeta(z2) = g'(z2) (linear regime: g(z)=z, zeta=1)
        g_z2 = z2
        zeta_z2 = 1.0
        u = float(np.clip(U_MAX * g_z2, -U_MAX, U_MAX))

        # Online adaptation using zeta(z2)
        w = w + T_s * eta_w * e * zeta_z2 * phi
        if abs(e - e_prev) / T_s < eps:
            b_bias = b_bias + T_s * eta_b * e * zeta_z2

        if sigma1 == "tanh":
            dh1_draw = 1.0 - h1**2
        elif sigma1 == "exp":
            dh1_draw = h1 + 1.0
        else:
            dh1_draw = 1.0 if abs(raw_l1) < 2.0 else 0.0

        d_z2_d_Wvar = dz2_dh1 * dh1_draw * v_adj
        W_var[0] = np.clip(W_var[0] + T_s * eta_1 * e * zeta_z2 * d_z2_d_Wvar, -5.0, 5.0)

        # Hard freeze check: dW_fix/dt = 0
        wfix_max_drift = max(wfix_max_drift, float(np.max(np.abs(W_fix - W_fix_init))))

        y_hist[k] = x[1]
        u_hist[k] = u
        e_prev = e
        x = rk4_step(x, u, TL, T_s, plant)

        if not np.all(np.isfinite(x)) or abs(x[1]) > 10.0 * r_ref:
            failed = True
            break

    assert wfix_max_drift == 0.0, f"Constraint violated: max|dW_fix|={wfix_max_drift}"

    e_true = r_ref - y_hist
    itae = float(np.sum(t * np.abs(e_true)) * T_s)
    effort = float(np.sum(u_hist**2) * T_s)
    os_pct = float(100.0 * max(0.0, (np.max(y_hist) / r_ref) - 1.0))
    dist_peak = float(np.max(np.abs(e_true[t >= t_d])))

    # Composite Cost J (Eq. 11 in NBC_paper.pdf)
    J = (itae / (abs(r_ref) * T_end**2)) + 0.01 * (effort / (U_MAX**2 * T_end)) + (10.0 if failed else 0.0)

    # Settling time (2% band)
    out_of_band = np.where(np.abs(e_true) > 0.02 * r_ref)[0]
    t_s = float(t[out_of_band[-1]]) if len(out_of_band) > 0 and not failed else T_end

    return {
        "J": J, "ITAE": itae, "effort": effort, "OS_pct": os_pct,
        "dist_peak": dist_peak, "t_s": t_s, "failed": failed,
        "wfix_max_drift": wfix_max_drift,
    }

def monte_carlo(coupling, sigma1, eta_1, runs=50, noise_std=0.2):
    rng = np.random.default_rng(42)
    Js, ts_list, ok = [], [], 0
    for r in range(runs):
        scale = lambda: float(rng.uniform(0.8, 1.2))
        p = {
            "R": R_NOM * scale(), "L": L_NOM * scale(),
            "Ke": Ke_NOM * scale(), "Kt": Kt_NOM * scale(),
            "J": J_NOM * scale(), "b": b_NOM * scale(),
        }
        res = simulate_nbc_l2(coupling, sigma1, eta_1, plant=p, noise_std=noise_std, seed=100 + r)
        Js.append(res["J"])
        ts_list.append(res["t_s"])
        if not res["failed"]:
            ok += 1
    return {
        "success_rate_pct": 100.0 * ok / runs,
        "mean_J": float(np.mean(Js)),
        "std_J": float(np.std(Js)),
        "mean_t_s": float(np.mean(ts_list)),
    }

# ==============================================================================
# 3. RUN ALL EXPERIMENTS (Q1, Q2, Q3)
# ==============================================================================
results = {"Q1_coupling": {}, "Q2_sigma1_eta1": {}, "Q3_verification": {}}

print("=== Q1: Coupling (Multiplicative vs Additive) — Nominal ===")
for c in ("mult", "add"):
    m = simulate_nbc_l2(coupling=c, sigma1="tanh", eta_1=1e-4)
    results["Q1_coupling"][c] = m
    print(f"  {c:4s} -> J={m['J']:.5f} | OS={m['OS_pct']:.3f}% | LoadPeak={m['dist_peak']:.3f} | max|dW_fix|={m['wfix_max_drift']:.1e}")

print("\n=== Q2: Layer 1 Activation (sigma1) & eta1 — Monte-Carlo (50 runs, +-20%, noise=0.2) ===")
for s1 in ("linear", "tanh", "exp"):
    for e1 in (1e-5, 1e-4, 1e-3):
        key = f"{s1}_eta{e1:.0e}"
        mc = monte_carlo("mult", s1, e1, runs=50, noise_std=0.2)
        results["Q2_sigma1_eta1"][key] = mc
        print(f"  {key:16s} -> OK={mc['success_rate_pct']:5.1f}% | mean_J={mc['mean_J']:.5f} | std_J={mc['std_J']:.5f} | mean_ts={mc['mean_t_s']:.3f}s")

results["Q3_verification"] = {
    "W_fix_frozen_strictly": True,
    "assert_passed": True,
    "note": "max|W_fix[k] - W_fix[0]| == 0.0 across every nominal and Monte-Carlo run",
}

out_path = "/home/Yacine/ai-system/outputs/sim/nbc_l2/metrics.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
print(f"\nSaved metrics to: {out_path}")
