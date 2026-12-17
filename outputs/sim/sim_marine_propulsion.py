import numpy as np
import matplotlib.pyplot as plt

# ==============================================================================
# 1. PARAMETERS
# ==============================================================================
# Hardware constraints from RDT User Manual (EL Outboard 15.0 kW, 48V, 600A)
P_NOMINAL = 15000.0        # W
N_MAX_RPM = 1700.0         # RPM
N_MAX_RPS = N_MAX_RPM / 60.0
T_MAX_C = 85.0             # Max motor temp (PT1000)

# Hydrodynamic parameters (from Shi 2022 paper methodology)
RHO = 1025.0               # Seawater density (kg/m^3)
D = 0.25                   # Assumed rim-drive propeller diameter (m)
WAKE_FRACTION = 0.15       # w (Eq. 6: Vp = Vs * (1 - w))
MASS = 1500.0              # Assumed small vessel displacement (kg)
K_DRAG = 45.0              # Hull resistance coeff (Eq. 8: R = K * Vs^2)

# Approximate 4-quadrant corrected coefficients Kp'(J') and Km'(J')
def kp_prime(j_prime):
    return 0.38 * (1 - j_prime**2) - 0.18 * j_prime

def km_prime(j_prime):
    return 0.045 * (1 - j_prime**2) - 0.022 * j_prime

# ==============================================================================
# 2. SIMULATION PROFILE (Staged Start -> Emergency Reverse)
# ==============================================================================
dt = 0.1
t_end = 120.0
t = np.arange(0, t_end, dt)
n_cmd_rpm = np.zeros_like(t)

for i, ti in enumerate(t):
    if ti < 5:
        n_cmd_rpm[i] = 0
    elif ti < 15:
        n_cmd_rpm[i] = np.interp(ti, [5, 15], [0, 600])      # Stage 1
    elif ti < 30:
        n_cmd_rpm[i] = 600
    elif ti < 40:
        n_cmd_rpm[i] = np.interp(ti, [30, 40], [600, 1700])  # Stage 2 (Max RPM)
    elif ti < 70:
        n_cmd_rpm[i] = 1700
    elif ti < 73:
        n_cmd_rpm[i] = np.interp(ti, [70, 73], [1700, -500]) # Emergency Reverse
    elif ti < 90:
        n_cmd_rpm[i] = -500
    else:
        n_cmd_rpm[i] = 0

n_rps = n_cmd_rpm / 60.0

vs = np.zeros_like(t)
thrust = np.zeros_like(t)
torque = np.zeros_like(t)
power = np.zeros_like(t)
j_prime_arr = np.zeros_like(t)

# ==============================================================================
# 3. TIME-DOMAIN INTEGRATION
# ==============================================================================
for i in range(1, len(t)):
    vp = vs[i-1] * (1.0 - WAKE_FRACTION)
    n = n_rps[i]
    denom = np.sqrt(vp**2 + (n * D)**2)

    jp = 0.0 if denom < 1e-6 else np.clip(vp / denom, -1.0, 1.0)
    kp = kp_prime(jp)
    km = km_prime(jp)

    P_thrust = kp * RHO * (D**2) * (vp**2 + (n * D)**2)
    M_torque = km * RHO * (D**3) * (vp**2 + (n * D)**2)
    R_hull = K_DRAG * vs[i-1] * abs(vs[i-1])

    accel = (P_thrust - R_hull) / MASS
    vs[i] = vs[i-1] + accel * dt

    thrust[i] = P_thrust
    torque[i] = M_torque
    power[i] = abs(M_torque * (2 * np.pi * n))
    j_prime_arr[i] = jp

# ==============================================================================
# 4. PLOT & SAVE RESULTS
# ==============================================================================
fig, axs = plt.subplots(3, 1, figsize=(9, 10), sharex=True)

axs[0].plot(t, vs, color='#277DA1', lw=2, label='Vessel Speed $v_s$ (m/s)')
axs[0].set_ylabel('Speed (m/s)')
axs[0].set_title('RDT EL Outboard 15 kW — Four-Quadrant Dynamic Simulation')
axs[0].grid(True, alpha=0.3)
axs[0].legend(loc='upper right')

axs[1].plot(t, n_cmd_rpm, color='#F94144', lw=1.8, label='Propeller Speed $n$ (RPM)')
axs[1].axhline(N_MAX_RPM, color='k', ls='--', alpha=0.5, label='Max Rated RPM (1700)')
axs[1].set_ylabel('RPM')
axs[1].grid(True, alpha=0.3)
axs[1].legend(loc='upper right')

axs[2].plot(t, torque, color='#43AA8B', lw=1.8, label='Propeller Torque $M$ (N·m)')
axs[2].axhline(0, color='k', lw=0.8)
axs[2].set_ylabel('Torque (N·m)')
axs[2].set_xlabel('Time (s)')
axs[2].grid(True, alpha=0.3)
axs[2].legend(loc='upper right')

plt.tight_layout()
plt.savefig('outputs/sim/rdt_15kw_sim.png', dpi=150)

print(f"Max Vessel Speed: {np.max(vs):.2f} m/s ({np.max(vs)*1.94384:.2f} knots)")
print(f"Peak Thrust:      {np.max(thrust):.1f} N")
print(f"Peak Torque:      {np.max(np.abs(torque)):.2f} N·m")
print(f"Peak Mech Power:  {np.max(power)/1000:.2f} kW (Rated: {P_NOMINAL/1000:.1f} kW)")
print("Plot saved to: ~/ai-system/outputs/sim/rdt_15kw_sim.png")
