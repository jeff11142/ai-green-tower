# Golden Floor furniture builders (run inside Blender, imported by build_golden_floor.py).
# Each builder draws one blueprint furniture item inside its blueprint rectangle (local frame of golden_lib.Kit:
# u along the back side, v away from it, z up from the finished floor). Nothing is drawn outside the rectangle,
# so the Phase 2 clearance / navigation results (which use the same rectangles) stay valid.
import math

TAU = 2 * math.pi

# ------------------------------------------------------------------ small parts
def legs4(K, P, u0, v0, u1, v1, h, r=0.014, mat="metal_dark", inset=0.05):
    for u in (u0 + inset, u1 - inset):
        for v in (v0 + inset, v1 - inset):
            K.cyl(u, v, 0, r, h, P[mat], seg=12)

def groove_u(K, P, u, v, z0, z1):            # vertical door gap on a front face at v
    K.box(u - 0.0015, v - 0.004, z0, u + 0.0015, v + 0.0005, z1, P["black"], bev=0)

def groove_z(K, P, z, v, u0, u1):            # horizontal gap
    K.box(u0, v - 0.004, z - 0.0015, u1, v + 0.0005, z + 0.0015, P["black"], bev=0)

def books(K, P, u, v, z, n=4, w=0.24):
    cols = ["linen_dark", "sage", "paper", "charcoal", "terracotta", "fabric_beige"]
    x = u
    for i in range(n):
        t = 0.025 + 0.012 * ((i * 7) % 3)
        K.box(x, v, z, x + t, v + 0.17 + 0.02 * (i % 2), z + w - 0.03 * (i % 3), P[cols[i % len(cols)]], bev=0.002)
        x += t + 0.002

def vase(K, P, u, v, z, h=0.28, r=0.07, mat="ceramic"):
    K.cyl(u, v, z, r * 0.7, h * 0.12, P[mat], seg=28)
    K.cyl(u, v, z + h * 0.12, r * 0.7, h * 0.5, P[mat], seg=28, r2=r)
    K.cyl(u, v, z + h * 0.62, r, h * 0.38, P[mat], seg=28, r2=r * 0.45)

def table_lamp(K, P, u, v, z, k=2700):
    K.cyl(u, v, z, 0.065, 0.025, P["brass"], seg=32)
    K.cyl(u, v, z + 0.025, 0.008, 0.28, P["brass"], seg=12)
    K.cyl(u, v, z + 0.24, 0.13, 0.19, P["lampshade"], seg=40, r2=0.10)
    K.light("point", u, v, z + 0.3, power=18, radius=0.05, k=k, group="lamp")

def handle_bar(K, P, u, v, z0, z1):
    K.box(u - 0.008, v, z0, u + 0.008, v + 0.022, z1, P["metal_dark"], bev=0.003)

# ------------------------------------------------------------------ residence
def bed_double(K, P, f):
    W, D = K.W, K.D
    K.box(0.12, 0.2, 0, W - 0.12, D - 0.2, 0.12, P["black"], bev=0.004)                       # recessed plinth
    K.box(0.0, 0.07, 0.12, W, D, 0.32, P["walnut"], bev=0.008)                                 # frame
    K.box(0.04, 0.1, 0.32, W - 0.04, D - 0.04, 0.52, P["linen"], bev=0.045, seg=5)             # mattress
    K.box(-0.0, 0.78, 0.5, W, D, 0.58, P["fabric_beige"], bev=0.06, seg=5)                     # duvet
    K.box(0.0, D - 0.62, 0.58, W, D - 0.28, 0.615, P["linen_dark"], bev=0.02, seg=3)          # throw
    for a, b in ((0.12, W/2 - 0.03), (W/2 + 0.03, W - 0.12)):
        K.hexa([(a, 0.2, 0.52), (b, 0.2, 0.52), (b, 0.62, 0.52), (a, 0.62, 0.52),
                (a, 0.14, 0.78), (b, 0.14, 0.78), (b, 0.5, 0.66), (a, 0.5, 0.66)], P["linen"], bev=0.06, seg=5)
    n = 4
    for i in range(n):                                                                         # channel headboard
        K.box(i * W/n + 0.004, 0.0, 0.32, (i + 1) * W/n - 0.004, 0.085, 1.18, P["fabric_grey"], bev=0.035, seg=4)
    K.box(0, 0, 0.12, W, 0.05, 1.12, P["walnut"], bev=0.004)

def nightstand(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.01, 0.02, 0.14, W - 0.01, D - 0.03, h, P["walnut"], bev=0.004)
    legs4(K, P, 0.01, 0.02, W - 0.01, D - 0.03, 0.14, r=0.011, inset=0.04)
    groove_z(K, P, h - 0.16, D - 0.03, 0.02, W - 0.02)
    K.box(W/2 - 0.06, D - 0.03, h - 0.12, W/2 + 0.06, D - 0.012, h - 0.11, P["brass"], bev=0.002)
    table_lamp(K, P, W * 0.42, D * 0.45, h)
    books(K, P, W * 0.62, 0.06, h, n=2, w=0.2) if W > 0.4 else None

def wardrobe(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    d = D - 0.025
    K.box(0.02, 0.03, 0, W - 0.02, d - 0.04, 0.08, P["black"], bev=0.002)
    K.box(0, 0, 0.08, W, d, h, P["oak"], bev=0.003)
    n = 3 if W > 1.35 else 2
    for i in range(1, n): groove_u(K, P, i * W / n, d, 0.09, h - 0.01)
    for i in range(n):
        uh = (i + 0.5) * W / n + (W / n * 0.38) * (1 if i % 2 == 0 else -1)
        handle_bar(K, P, uh, d, 0.95, 1.35)

def hanging_closet(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    t = 0.022
    K.box(0, 0, 0, t, D, h, P["oak"]); K.box(W - t, 0, 0, W, D, h, P["oak"])
    K.box(0, 0, h - t, W, D, h, P["oak"]); K.box(t, 0, 1.86, W - t, D, 1.86 + t, P["oak"])
    K.box(t, 0, 0, W - t, D, 0.08, P["black"])
    K.box(t, 0.0, 0.08, W - t, D - 0.01, 0.48, P["oak"])                                      # drawers
    groove_z(K, P, 0.28, D - 0.01, t, W - t)
    for u in (W * 0.25, W * 0.75): handle_bar(K, P, u, D - 0.01, 0.36, 0.38) if False else K.box(u - 0.08, D - 0.012, 0.42, u + 0.08, D, 0.428, P["brass"])
    K.box(t, 0, 0.48, W - t, 0.01, 1.86, P["linen"], bev=0)                                    # back panel
    K.cyl(t, D * 0.5, 1.74, 0.012, W - 2 * t, P["chrome"], axis="u", seg=12)                   # rail
    cols = ["linen_dark", "fabric_beige", "fabric_grey", "sage", "linen", "charcoal", "terracotta"]
    u = 0.12; i = 0
    while u < W - 0.12:
        L = 0.62 + 0.25 * ((i * 5) % 3) / 2; th = 0.035 + 0.01 * (i % 2)
        K.box(u, D * 0.5 - 0.22, 1.72 - L, u + th, D * 0.5 + 0.22, 1.71, P[cols[i % len(cols)]], bev=0.012, seg=3)
        K.cyl(u + th/2, D * 0.5, 1.71, 0.004, 0.04, P["chrome"], seg=8)
        u += th + 0.045; i += 1
    for k in range(3):
        K.box(0.15 + k * 0.42, 0.05, 1.86 + t, 0.5 + k * 0.42, D - 0.1, 1.86 + t + 0.18, P[cols[(k + 2) % 7]], bev=0.02, seg=3)
    K.light("area", W/2, D * 0.6, h - 0.03, power=12, size=(W - 0.1, 0.05), k=2700, group="closet")

def storage_cabinet(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    legs4(K, P, 0, 0.02, W, D, 0.14, r=0.012, inset=0.06)
    K.box(0.01, 0.02, 0.14, W - 0.01, D - 0.01, h - 0.03, P["oak"], bev=0.003)
    K.box(0, 0.0, h - 0.03, W, D, h, P["walnut"], bev=0.004)
    n = max(2, round(W / 0.45))
    for i in range(1, n): groove_u(K, P, i * W / n, D - 0.01, 0.15, h - 0.04)
    groove_z(K, P, h - 0.1, D - 0.01, 0.02, W - 0.02)
    if W > 1.0:
        vase(K, P, W * 0.2, D * 0.5, h, h=0.32, r=0.075)
        books(K, P, W * 0.55, 0.07, h, n=5, w=0.22)
        vase(K, P, W * 0.85, D * 0.5, h, h=0.18, r=0.06, mat="terracotta")

def shoe_cabinet(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, 0.16, W, D, h, P["oak"], bev=0.003)
    for i in (1,): groove_u(K, P, W / 2, D, 0.17, h - 0.01)
    groove_z(K, P, h - 0.06, D, 0.01, W - 0.01)
    K.box(0.04, 0.03, 0.15, W - 0.04, 0.06, 0.158, P["led_res"], bev=0)
    K.light("area", W/2, D * 0.5, 0.15, power=6, size=(W - 0.1, 0.05), k=2700, down=True, group="cove")
    K.box(W * 0.62, D * 0.25, h, W * 0.88, D * 0.75, h + 0.02, P["walnut"], bev=0.006)           # key tray
    vase(K, P, W * 0.25, D * 0.5, h, h=0.24, r=0.06, mat="charcoal")

def sofa(K, P, f, arms=True, n=3):
    W, D = K.W, K.D
    for u in (0.08, W - 0.08):
        for v in (0.08, D - 0.08): K.box(u - 0.02, v - 0.02, 0, u + 0.02, v + 0.02, 0.1, P["metal_dark"], bev=0.004)
    K.box(0, 0, 0.1, W, D, 0.36, P["fabric_grey"], bev=0.025, seg=3)
    a = 0.17 if arms else 0.0
    if arms:
        K.box(0, 0, 0.36, a, D, 0.62, P["fabric_grey"], bev=0.045, seg=4)
        K.box(W - a, 0, 0.36, W, D, 0.62, P["fabric_grey"], bev=0.045, seg=4)
    K.box(a, 0, 0.36, W - a, 0.2, 0.74, P["fabric_grey"], bev=0.04, seg=4)
    cw = (W - 2 * a) / n
    for i in range(n):
        u0 = a + i * cw + 0.006; u1 = a + (i + 1) * cw - 0.006
        K.box(u0, 0.2, 0.36, u1, D - 0.02, 0.5, P["fabric_grey"], bev=0.05, seg=5)
        K.hexa([(u0, 0.2, 0.48), (u1, 0.2, 0.48), (u1, 0.4, 0.48), (u0, 0.4, 0.48),
                (u0, 0.16, 0.82), (u1, 0.16, 0.82), (u1, 0.33, 0.82), (u0, 0.33, 0.82)], P["fabric_grey"], bev=0.055, seg=5)
    for u in (a + 0.06, W - a - 0.46):
        K.hexa([(u, 0.34, 0.5), (u + 0.4, 0.34, 0.5), (u + 0.4, 0.5, 0.5), (u, 0.5, 0.5),
                (u + 0.02, 0.3, 0.88), (u + 0.38, 0.3, 0.88), (u + 0.38, 0.42, 0.88), (u + 0.02, 0.42, 0.88)],
               P["fabric_beige"] if u < W/2 else P["linen_dark"], bev=0.07, seg=5)

def sofa_main(K, P, f): sofa(K, P, f)

def sofa_chaise(K, P, f):                     # ottoman / chaise extension
    W, D = K.W, K.D
    for u in (0.06, W - 0.06):
        for v in (0.06, D - 0.06): K.box(u - 0.02, v - 0.02, 0, u + 0.02, v + 0.02, 0.1, P["metal_dark"], bev=0.004)
    K.box(0, 0, 0.1, W, D, 0.36, P["fabric_grey"], bev=0.025, seg=3)
    K.box(0.01, 0.01, 0.36, W - 0.01, D - 0.01, 0.5, P["fabric_grey"], bev=0.05, seg=5)
    K.box(W * 0.15, D * 0.25, 0.5, W * 0.85, D * 0.7, 0.53, P["linen_dark"], bev=0.012, seg=3)

def tv_console(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    wall = f.get("_against_wall", False)
    if wall:
        K.box(0, 0.02, 0.2, W, D, h - 0.1, P["walnut"], bev=0.004)
        K.box(0.05, 0.05, 0.19, W - 0.05, 0.08, 0.2, P["led_res"], bev=0)
        tz0, tv = 0.95, 0.0
        K.box(W/2 - 0.73, tv, tz0, W/2 + 0.73, tv + 0.03, tz0 + 0.84, P["black"], bev=0.004)
        K.box(W/2 - 0.72, tv + 0.0295, tz0 + 0.01, W/2 + 0.72, tv + 0.031, tz0 + 0.83, P["screen_off"], bev=0)
    else:
        K.box(0, 0, 0.12, W, D, h - 0.05, P["walnut"], bev=0.004)
        legs4(K, P, 0, 0, W, D, 0.12, r=0.013, inset=0.08)
        K.box(W/2 - 0.2, D * 0.25, h - 0.05, W/2 + 0.2, D * 0.6, h - 0.035, P["metal_dark"], bev=0.003)   # TV stand
        K.box(W/2 - 0.02, D * 0.38, h - 0.035, W/2 + 0.02, D * 0.48, h + 0.12, P["metal_dark"], bev=0.003)
        tz0 = h + 0.08
        K.box(W/2 - 0.73, D * 0.42, tz0, W/2 + 0.73, D * 0.46, tz0 + 0.84, P["black"], bev=0.004)
        K.box(W/2 - 0.72, D * 0.459, tz0 + 0.01, W/2 + 0.72, D * 0.461, tz0 + 0.83, P["screen_off"], bev=0)
    for i in (1, 2): groove_u(K, P, i * W / 3, D, 0.13, h - 0.06)
    books(K, P, 0.12, D * 0.3, h - 0.05, n=3, w=0.2)
    vase(K, P, W - 0.18, D * 0.5, h - 0.05, h=0.26, r=0.06)

def side_chair(K, P, cu, cv, face_v=1, seat="fabric_beige"):
    """Wood side chair centred at (cu, cv), seat facing +v if face_v > 0."""
    s = 0.22
    for du in (-s + 0.03, s - 0.03):
        for dv in (-s + 0.03, s - 0.03): K.box(cu + du - 0.015, cv + dv - 0.015, 0, cu + du + 0.015, cv + dv + 0.015, 0.44, P["oak"], bev=0.004)
    K.box(cu - s, cv - s, 0.42, cu + s, cv + s, 0.46, P["oak"], bev=0.006)
    K.box(cu - s + 0.02, cv - s + 0.02, 0.46, cu + s - 0.02, cv + s - 0.02, 0.5, P[seat], bev=0.018, seg=3)
    bv = cv - face_v * (s - 0.03)
    for du in (-s + 0.03, s - 0.03): K.box(cu + du - 0.015, bv - 0.015, 0.44, cu + du + 0.015, bv + 0.015, 0.84, P["oak"], bev=0.004)
    K.box(cu - s + 0.01, bv - 0.02, 0.66, cu + s - 0.01, bv + 0.02, 0.84, P["oak"], bev=0.008)

def desk_set(K, P, f):
    W, D = K.W, K.D
    dd = 0.6
    K.box(0, 0, 0.72, W, dd, 0.75, P["oak"], bev=0.004)
    for u in (0.04, W - 0.06):
        K.box(u, 0.03, 0, u + 0.02, dd - 0.03, 0.03, P["metal_dark"]); K.box(u, dd/2 - 0.015, 0, u + 0.02, dd/2 + 0.015, 0.72, P["metal_dark"])
    K.box(0.06, 0.02, 0.6, W - 0.06, 0.04, 0.72, P["metal_dark"], bev=0.002)
    table_lamp(K, P, 0.2, 0.15, 0.75, k=3000)
    lap = W * 0.32
    K.box(lap - 0.17, 0.25, 0.75, lap + 0.17, 0.48, 0.765, P["steel"], bev=0.004)
    K.hexa([(lap - 0.17, 0.24, 0.765), (lap + 0.17, 0.24, 0.765), (lap + 0.17, 0.25, 0.765), (lap - 0.17, 0.25, 0.765),
            (lap - 0.17, 0.2, 0.98), (lap + 0.17, 0.2, 0.98), (lap + 0.17, 0.21, 0.98), (lap - 0.17, 0.21, 0.98)], P["screen_on"], bev=0.002)
    books(K, P, W - 0.4, 0.05, 0.75, n=4, w=0.24)
    for cu in (W / 2 - 0.31, W / 2 + 0.31): side_chair(K, P, cu, D - 0.24, face_v=-1)   # = the two seat spots of the anchor (0.62 m apart)

def fridge(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.01, 0, 0, W - 0.01, D - 0.02, h, P["steel"], bev=0.008)
    groove_z(K, P, h * 0.62, D - 0.02, 0.02, W - 0.02)
    K.box(W - 0.07, D - 0.02, h * 0.66, W - 0.05, D, h * 0.9, P["chrome"], bev=0.003)
    K.box(W - 0.07, D - 0.02, h * 0.3, W - 0.05, D, h * 0.56, P["chrome"], bev=0.003)

def tall_cabinet(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.0, 0, 0.08, W, D - 0.01, h, P["oak"], bev=0.003)
    K.box(0.02, 0.02, 0, W - 0.02, D - 0.05, 0.08, P["black"])
    K.box(0.02, D - 0.012, 0.82, W - 0.02, D, 1.4, P["screen_off"], bev=0.003)                    # oven
    K.box(0.04, D - 0.004, 1.32, W - 0.04, D + 0.0, 1.36, P["steel"], bev=0.002)
    K.box(0.02, D - 0.012, 1.46, W - 0.02, D, 1.82, P["screen_off"], bev=0.003)                   # microwave
    groove_z(K, P, 0.8, D - 0.01, 0.0, W); groove_z(K, P, 1.88, D - 0.01, 0.0, W)

def base_counter(K, P, f, sink=False, cook=False):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.0, 0.0, 0.1, W, D - 0.03, h - 0.03, P["lacquer"], bev=0.002)
    K.box(0.0, 0.0, 0, W, D - 0.08, 0.1, P["black"])
    groove_z(K, P, h - 0.07, D - 0.03, 0.0, W)
    if W > 0.7: groove_u(K, P, W / 2, D - 0.03, 0.1, h - 0.08)
    top = P["marble"]; t0 = h - 0.03
    if sink:
        a0, a1, b0, b1 = 0.14, W - 0.14, 0.12, D - 0.12
        K.box(0, 0, t0, W, b0, h, top, bev=0.002); K.box(0, b1, t0, W, D, h, top, bev=0.002)
        K.box(0, b0, t0, a0, b1, h, top, bev=0); K.box(a1, b0, t0, W, b1, h, top, bev=0)
        K.box(a0, b0, h - 0.2, a1, b1, h - 0.19, P["steel"], bev=0)
        for (u0, v0, u1, v1) in ((a0, b0, a0 + 0.01, b1), (a1 - 0.01, b0, a1, b1), (a0, b0, a1, b0 + 0.01), (a0, b1 - 0.01, a1, b1)):
            K.box(u0, v0, h - 0.2, u1, v1, h - 0.03, P["steel"], bev=0)
        K.cyl(W/2, 0.06, h, 0.022, 0.03, P["chrome"], seg=20)
        K.cyl(W/2, 0.06, h + 0.03, 0.012, 0.3, P["chrome"], seg=16)
        K.cyl(W/2, 0.06, h + 0.31, 0.012, 0.2, P["chrome"], seg=16, axis="v")
    else:
        K.box(0, 0, t0, W, D, h, top, bev=0.002)
    if cook:
        K.box(0.06, 0.08, h, W - 0.06, D - 0.06, h + 0.006, P["screen_off"], bev=0.002)
        for (cu, cv, r) in ((W * 0.3, D * 0.35, 0.09), (W * 0.7, D * 0.35, 0.07), (W * 0.3, D * 0.68, 0.07), (W * 0.7, D * 0.68, 0.09)):
            K.cyl(cu, cv, h + 0.006, r, 0.0008, P["charcoal"], seg=40)
    # backsplash + upper cabinet with under-cabinet LED — no upper cabinet in front of a window (f["_windows"], local u)
    segs = free_segments(W, [(a, b) for a, b, sill, head in f.get("_windows", []) if sill < 2.2 and head > 1.5])
    for a, b, sill, head in f.get("_windows", []):
        a, b = max(a, 0.0), min(b, W)
        if b > a: K.box(a, 0, h, b, 0.012, min(sill, 1.5), P["marble"], bev=0)
    for (a, b) in segs:
        K.box(a, 0, h, b, 0.012, 1.5, P["marble"], bev=0)
        if b - a < 0.25: continue
        K.box(a, 0, 1.5, b, 0.36, 2.2, P["oak"], bev=0.003)
        groove_u(K, P, (a + b) / 2, 0.36, 1.51, 2.19) if b - a > 0.7 else None
        K.box(a + 0.03, 0.27, 1.495, b - 0.03, 0.3, 1.5, P["led_res"], bev=0)
        K.light("area", (a + b) / 2, 0.28, 1.49, power=8 * (b - a) / max(W, 0.1), size=(b - a - 0.06, 0.04), k=3000, down=True, group="kitchen")
    if cook and segs and not f.get("_windows"):
        K.box(0.04, 0.0, 1.42, W - 0.04, 0.42, 1.5, P["steel"], bev=0.004)                            # hood visor
    elif not cook:
        vase(K, P, W * 0.75, D * 0.7, h, h=0.14, r=0.05, mat="terracotta")

def free_segments(W, blocked):
    """[0, W] minus the blocked (a, b) intervals."""
    segs = [(0.0, W)]
    for a, b in blocked:
        out = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1: out.append((s0, s1)); continue
            if a > s0: out.append((s0, a))
            if b < s1: out.append((b, s1))
        segs = out
    return segs

def sink_counter(K, P, f): base_counter(K, P, f, sink=True)
def cooktop_counter(K, P, f): base_counter(K, P, f, cook=True)

def toilet(K, P, f):
    W, D = K.W, K.D
    K.box(0.0, 0, 0, W, 0.14, 1.05, P["lacquer"], bev=0.004)
    K.box(W/2 - 0.12, 0.139, 0.9, W/2 + 0.12, 0.146, 1.0, P["chrome"], bev=0.002)
    K.box(W/2 - 0.17, 0.14, 0.3, W/2 + 0.17, 0.66, 0.41, P["ceramic"], bev=0.075, seg=6)
    K.box(W/2 - 0.175, 0.15, 0.41, W/2 + 0.175, 0.67, 0.435, P["ceramic"], bev=0.06, seg=6)

def vanity(K, P, f):
    W, D = K.W, K.D
    K.box(0, 0, 0.38, W, D - 0.01, 0.82, P["walnut"], bev=0.004)
    groove_z(K, P, 0.62, D - 0.01, 0.01, W - 0.01)
    K.box(0, 0, 0.82, W, D, 0.85, P["marble"], bev=0.003)
    K.cyl(W/2, D * 0.55, 0.85, 0.16, 0.12, P["ceramic"], seg=48, r2=0.19, bev=0.004)
    K.cyl(W/2, D * 0.55, 0.9, 0.15, 0.08, P["chrome"], seg=40) if False else None
    K.cyl(W/2, 0.06, 0.85, 0.02, 0.3, P["chrome"], seg=16)
    K.cyl(W/2, 0.06, 1.13, 0.01, 0.13, P["chrome"], seg=12, axis="v")
    mw = min(W * 0.9, 0.8)
    if not win_over(f, getattr(K, "u0", 0.0), getattr(K, "u0", 0.0) + W, 1.86):   # window behind: daylight, no mirror
        K.box(W/2 - mw/2 - 0.01, 0.0, 1.04, W/2 + mw/2 + 0.01, 0.012, 1.86, P["led_bath"], bev=0)
        K.box(W/2 - mw/2, 0.012, 1.05, W/2 + mw/2, 0.03, 1.85, P["mirror"], bev=0.004)
        K.light("area", W/2, 0.06, 1.45, power=14, size=(mw, 0.6), k=3500, face=True, group="bath")
    vase(K, P, W * 0.12, D * 0.5, 0.85, h=0.14, r=0.035, mat="charcoal")

def shower(K, P, f):
    W, D = K.W, K.D
    K.box(0, 0, 0, W, D, 0.03, P["stone"], bev=0.002)
    K.box(0.05, 0.05, 0.03, W - 0.05, 0.11, 0.032, P["steel"], bev=0)
    K.box(0.0, D - 0.012, 0.03, W * 0.62, D - 0.004, 2.05, P["glass"], bev=0.002)
    K.box(0.0, D - 0.016, 2.03, W * 0.62, D, 2.05, P["frame"], bev=0.001)
    K.cyl(W/2, 0.0, 2.15, 0.012, 0.32, P["chrome"], seg=12, axis="v")
    K.cyl(W/2, 0.32, 2.12, 0.13, 0.012, P["chrome"], seg=40)
    K.box(W/2 - 0.06, 0.0, 1.05, W/2 + 0.06, 0.03, 1.2, P["chrome"], bev=0.005)

# ------------------------------------------------------------------ office
def task_chair(K, P, f):
    W, D = K.W, K.D; cu, cv = W/2, D/2
    for i in range(5):
        a = i * TAU / 5 + 0.3
        K.rbox(cu + 0.15 * math.cos(a), cv + 0.15 * math.sin(a), 0.05, 0.3, 0.04, 0.035, a, P["metal_dark"], bev=0.008)
        K.cyl(cu + 0.29 * math.cos(a), cv + 0.29 * math.sin(a), 0.0, 0.025, 0.05, P["rubber"], seg=12)
    K.cyl(cu, cv, 0.08, 0.032, 0.32, P["chrome"], seg=20)
    K.box(cu - 0.22, cv - 0.2, 0.4, cu + 0.22, cv + 0.2, 0.43, P["charcoal"], bev=0.01)
    K.box(cu - 0.25, cv - 0.21, 0.43, cu + 0.25, cv + 0.24, 0.5, P["fabric_grey"], bev=0.03, seg=4)
    bv0 = cv - 0.24
    K.hexa([(cu - 0.23, bv0, 0.54), (cu + 0.23, bv0, 0.54), (cu + 0.23, bv0 + 0.035, 0.54), (cu - 0.23, bv0 + 0.035, 0.54),
            (cu - 0.22, bv0 - 0.06, 1.05), (cu + 0.22, bv0 - 0.06, 1.05), (cu + 0.22, bv0 - 0.025, 1.05), (cu - 0.22, bv0 - 0.025, 1.05)],
           P["mesh_black"], bev=0.012, seg=3)
    K.box(cu - 0.04, bv0 - 0.01, 0.43, cu + 0.04, bv0 + 0.03, 0.56, P["charcoal"], bev=0.006)
    for s in (-1, 1):
        u = cu + s * 0.27
        K.box(u - 0.015, cv - 0.06, 0.45, u + 0.015, cv - 0.02, 0.66, P["charcoal"], bev=0.006)
        K.box(u - 0.035, cv - 0.15, 0.66, u + 0.035, cv + 0.12, 0.69, P["rubber"], bev=0.012, seg=3)

def win_over(f, u0, u1, below):
    """Any window behind f overlapping local u-range [u0, u1] whose sill is below `below` (m above the floor)."""
    return any(a < u1 and b > u0 and sill < below for a, b, sill, head in f.get("_windows", []))

def laptop(K, P, cu, v, z):
    K.box(cu - 0.17, v - 0.12, z, cu + 0.17, v + 0.11, z + 0.015, P["metal_dark"], bev=0.004)
    K.hexa([(cu - 0.17, v - 0.12, z + 0.015), (cu + 0.17, v - 0.12, z + 0.015), (cu + 0.17, v - 0.11, z + 0.015), (cu - 0.17, v - 0.11, z + 0.015),
            (cu - 0.17, v - 0.17, z + 0.23), (cu + 0.17, v - 0.17, z + 0.23), (cu + 0.17, v - 0.16, z + 0.23), (cu - 0.17, v - 0.16, z + 0.23)],
           P["metal_dark"], bev=0.002)

def monitor(K, P, cu, v, z):
    K.box(cu - 0.12, v - 0.08, z, cu + 0.12, v + 0.08, z + 0.012, P["metal_dark"], bev=0.004)
    K.box(cu - 0.02, v - 0.02, z, cu + 0.02, v + 0.0, z + 0.32, P["metal_dark"], bev=0.004)
    K.box(cu - 0.31, v - 0.045, z + 0.18, cu + 0.31, v - 0.02, z + 0.545, P["black"], bev=0.004)
    K.box(cu - 0.303, v - 0.0205, z + 0.19, cu + 0.303, v - 0.019, z + 0.535, P["screen_on"], bev=0)

def office_desk(K, P, f):
    W, D = K.W, K.D
    K.box(0, 0, 0.72, W, D, 0.745, P["oak"], bev=0.004)
    for u in (0.03, W - 0.06):
        K.box(u, 0.04, 0.0, u + 0.03, D - 0.04, 0.03, P["metal_dark"], bev=0.003)
        K.box(u, 0.04, 0.69, u + 0.03, D - 0.04, 0.72, P["metal_dark"], bev=0.003)
        K.box(u, D/2 - 0.03, 0.03, u + 0.03, D/2 + 0.03, 0.69, P["metal_dark"], bev=0.003)
    K.box(0.08, 0.005, 0.32, W - 0.08, 0.025, 0.7, P["fabric_grey"], bev=0.006)               # acoustic modesty panel
    for cu in ((W/2 - 0.33, W/2 + 0.33) if W >= 1.3 else (W/2,)): monitor(K, P, cu, 0.2, 0.745)   # narrow desk: one screen
    K.box(W/2 - 0.22, D - 0.27, 0.745, W/2 + 0.22, D - 0.14, 0.765, P["charcoal"], bev=0.004)
    K.box(W/2 + 0.3, D - 0.24, 0.745, W/2 + 0.36, D - 0.14, 0.77, P["charcoal"], bev=0.015, seg=3)
    K.cyl(W * 0.12, D - 0.2, 0.745, 0.04, 0.1, P["ceramic"], seg=24)
    K.box(W * 0.78, D - 0.35, 0.745, W * 0.93, D - 0.12, 0.755, P["paper"], bev=0.002)

def meeting_table(K, P, f):
    W, D = K.W, K.D
    K.box(0, 0, 0.71, W, D, 0.75, P["walnut"], bev=0.01, seg=3)
    for u in (W * 0.22, W * 0.78):
        K.box(u - 0.05, D/2 - 0.3, 0, u + 0.05, D/2 + 0.3, 0.02, P["metal_dark"], bev=0.004)
        K.box(u - 0.04, D/2 - 0.04, 0.02, u + 0.04, D/2 + 0.04, 0.71, P["metal_dark"], bev=0.004)
    K.box(W/2 - 0.15, D/2 - 0.06, 0.75, W/2 + 0.15, D/2 + 0.06, 0.755, P["steel"], bev=0.002)

def display(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.0, 0, h - 0.82, W, 0.05, h, P["black"], bev=0.004)
    K.box(0.01, 0.0495, h - 0.81, W - 0.01, 0.051, h - 0.01, P["screen_on"], bev=0)

def coffee_table_fallback(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, h - 0.03, W, D, h, P["marble"], bev=0.006)
    K.box(0.06, 0.06, 0, W - 0.06, D - 0.06, h - 0.03, P["walnut"], bev=0.004)

def high_table(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, h - 0.04, W, D, h, P["oak"], bev=0.006)
    for u in (0.15, W - 0.19):
        K.box(u, 0.05, 0, u + 0.04, D - 0.05, 0.04, P["metal_dark"], bev=0.004)
        K.box(u, D/2 - 0.03, 0.04, u + 0.04, D/2 + 0.03, h - 0.04, P["metal_dark"], bev=0.004)
    K.box(0.2, D/2 - 0.02, 0.25, W - 0.2, D/2 + 0.02, 0.28, P["metal_dark"], bev=0.004)
    K.box(W * 0.4, D * 0.3, h, W * 0.55, D * 0.62, h + 0.01, P["paper"], bev=0.002)
    K.cyl(W * 0.7, D * 0.5, h, 0.04, 0.1, P["ceramic"], seg=24)

def whiteboard(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, 0.9, W, 0.03, h, P["frame"], bev=0.003)
    K.box(0.01, 0.0295, 0.91, W - 0.01, 0.032, h - 0.01, P["whiteboard"], bev=0)
    K.box(0.1, 0.03, 0.88, W - 0.1, 0.08, 0.9, P["frame"], bev=0.003)

def kitchen_counter(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    sub = dict(f)
    base_counter(K, P, sub, sink=False)
    a0, a1 = W * 0.55, W * 0.55 + 0.5
    K.box(a0, 0.12, h - 0.2, a1, D - 0.12, h - 0.19, P["steel"], bev=0)
    K.cyl((a0 + a1)/2, 0.06, h, 0.012, 0.3, P["chrome"], seg=16); K.cyl((a0 + a1)/2, 0.06, h + 0.3, 0.012, 0.18, P["chrome"], seg=16, axis="v")
    K.box(0.15, 0.06, h, 0.5, 0.45, h + 0.42, P["black"], bev=0.01)                            # coffee machine
    K.box(0.22, 0.3, h + 0.1, 0.43, 0.46, h + 0.14, P["chrome"], bev=0.004)
    K.box(W - 0.65, 0.0, 0.1, W - 0.05, D - 0.028, h - 0.06, P["steel"], bev=0.004)            # under-counter fridge
    for k in range(3): K.cyl(W * 0.35 + k * 0.09, D * 0.7, h, 0.04, 0.1, P["ceramic"], seg=24)

def wc_fixtures(K, P, f):
    W, D = K.W, K.D
    from types import SimpleNamespace
    v = dict(f); vanity_w = 0.9
    sub = _SubKit(K, 0.0, vanity_w, 0.5); vanity(sub, P, v)
    sub = _SubKit(K, W - 0.6, W - 0.2, D); toilet(sub, P, v)

class _SubKit:
    """Draw into a parent Kit inside a u-slice [u0, u1] with depth D (used to compose multi-fixture items)."""
    def __init__(s, K, u0, u1, D): s.K, s.u0, s.W, s.D = K, u0, u1 - u0, D
    def __getattr__(s, n): return getattr(s.K, n)
    def box(s, u0, v0, z0, u1, v1, z1, *a, **k): s.K.box(u0 + s.u0, v0, z0, u1 + s.u0, v1, z1, *a, **k)
    def hexa(s, c, *a, **k): s.K.hexa([(u + s.u0, v, z) for u, v, z in c], *a, **k)
    def cyl(s, cu, cv, *a, **k): s.K.cyl(cu + s.u0, cv, *a, **k)
    def rbox(s, cu, cv, *a, **k): s.K.rbox(cu + s.u0, cv, *a, **k)
    def light(s, kind, u, v, z, **kw): s.K.light(kind, u + s.u0, v, z, **kw)

def printer(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.05, 0.05, 0, W - 0.05, D - 0.05, 0.6, P["charcoal"], bev=0.004)
    K.box(0.08, 0.1, 0.6, W - 0.08, D - 0.1, 1.0, P["paint_white"], bev=0.012)
    K.box(0.15, D - 0.1, 0.72, W - 0.15, D - 0.05, 0.74, P["paint_white"], bev=0.004)
    K.box(0.2, 0.18, 1.0, W - 0.2, D - 0.25, 1.01, P["black"], bev=0.002)
    K.box(0.25, D - 0.35, 1.0, W - 0.25, D - 0.12, 1.008, P["paper"], bev=0.001)

def terrace_chair(K, P, f):
    W, D = K.W, K.D; cu, cv = W/2, D/2
    # teak lounge chair centred on the TERRACE_SPOT marker (spot = where an agent sits)
    s = 0.3
    K.box(cu - s, cv - s, 0, cu - s + 0.05, cv + s, 0.6, P["deck"], bev=0.006)
    K.box(cu + s - 0.05, cv - s, 0, cu + s, cv + s, 0.6, P["deck"], bev=0.006)
    for i in range(6):
        K.box(cu - s + 0.05, cv - s + 0.02 + i * 0.1, 0.3, cu + s - 0.05, cv - s + 0.09 + i * 0.1, 0.33, P["deck"], bev=0.004)
    K.box(cu - s + 0.06, cv - s + 0.04, 0.33, cu + s - 0.06, cv + s - 0.02, 0.42, P["linen"], bev=0.035, seg=4)

# ------------------------------------------------------------------ lobby (Phase 4)
def reception_desk(K, P, f):
    """Boutique reception counter: stone front, walnut guest ledge, backlit plinth, staff worktop behind (v = 0 = staff side)."""
    W, D, h = K.W, K.D, f["h"]
    K.box(0.0, 0.0, 0.0, W, D, 0.08, P["black"], bev=0.002)
    K.box(0.02, 0.18, 0.08, W - 0.02, D - 0.02, h - 0.06, P["marble"], bev=0.004)
    K.box(0.0, D - 0.26, h - 0.06, W, D, h, P["walnut"], bev=0.006)
    K.box(0.02, 0.0, 0.72, W - 0.02, D - 0.26, 0.76, P["oak"], bev=0.004)
    K.box(0.02, 0.0, 0.08, 0.06, D - 0.26, 0.72, P["walnut"]); K.box(W - 0.06, 0.0, 0.08, W - 0.02, D - 0.26, 0.72, P["walnut"])
    K.box(0.06, D - 0.03, 0.085, W - 0.06, D - 0.015, 0.1, P["led_res"], bev=0)
    K.light("area", W/2, D - 0.03, 0.09, power=10, size=(W - 0.15, 0.03), k=3000, down=True, group="cove")
    for cu in (W * 0.3, W * 0.7): monitor(K, P, cu, 0.2, 0.76)
    K.box(W * 0.45, D - 0.2, h, W * 0.55, D - 0.06, h + 0.012, P["brass"], bev=0.003)
    vase(K, P, W - 0.25, D - 0.13, h, h=0.32, r=0.07, mat="ceramic")

def checkin_kiosk(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(W/2 - 0.18, D/2 - 0.12, 0, W/2 + 0.18, D/2 + 0.12, 0.02, P["metal_dark"], bev=0.004)
    K.box(W/2 - 0.06, D/2 - 0.05, 0.02, W/2 + 0.06, D/2 + 0.05, 0.95, P["metal_dark"], bev=0.006)
    K.box(W/2 - 0.2, D/2 - 0.025, 0.95, W/2 + 0.2, D/2 + 0.025, h, P["black"], bev=0.006)
    K.box(W/2 - 0.18, D/2 + 0.025, 1.0, W/2 + 0.18, D/2 + 0.027, h - 0.05, P["screen_on"], bev=0)

def service_counter(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, 0, W, D, 0.08, P["black"])
    K.box(0, 0, 0.08, W, D - 0.03, h - 0.04, P["walnut"], bev=0.004)
    for i in range(1, 4): groove_u(K, P, i * W / 4, D - 0.03, 0.1, h - 0.06)
    K.box(0, 0, h - 0.04, W, D, h, P["marble"], bev=0.004)
    for cu in (W * 0.3, W * 0.7):
        (laptop if win_over(f, 0, W, 2.0) else monitor)(K, P, cu, 0.25 if not win_over(f, 0, W, 2.0) else 0.35, h)
    K.box(W * 0.45, D - 0.3, h, W * 0.6, D - 0.08, h + 0.01, P["paper"], bev=0.002)

# ------------------------------------------------------------------ recreation (Phase 4)
def billiard_table(K, P, f):
    """Pool table filling the blueprint rect; cue clearance is a blueprint check. Pendant hangs from the ceiling."""
    W, D, h = K.W, K.D, f["h"]
    r = 0.11
    for u in (0.18, W - 0.18):
        for v in (0.16, D - 0.16): K.box(u - 0.07, v - 0.07, 0, u + 0.07, v + 0.07, h - 0.17, P["walnut"], bev=0.01)
    K.box(0.06, 0.06, h - 0.2, W - 0.06, D - 0.06, h - 0.06, P["walnut"], bev=0.01)
    K.box(r, r, h - 0.07, W - r, D - r, h - 0.045, P["felt"], bev=0.002)
    K.box(0, 0, h - 0.07, W, r, h, P["walnut"], bev=0.012); K.box(0, D - r, h - 0.07, W, D, h, P["walnut"], bev=0.012)
    K.box(0, r, h - 0.07, r, D - r, h, P["walnut"], bev=0.012); K.box(W - r, r, h - 0.07, W, D - r, h, P["walnut"], bev=0.012)
    for (u, v) in ((r, r), (W/2, r * 0.75), (W - r, r), (r, D - r), (W/2, D - r * 0.75), (W - r, D - r)):
        K.cyl(u, v, h - 0.072, 0.055, 0.075, P["black"], seg=20)
    cols = ["paint_white", "terracotta", "sage", "charcoal", "brass", "linen_dark", "leather"]
    for i in range(7):
        row = int((math.sqrt(8 * i + 1) - 1) / 2); k = i - row * (row + 1) // 2
        K.cyl(W * 0.72 + row * 0.05, D/2 + (k - row / 2) * 0.058, h - 0.045, 0.028, 0.056, P[cols[i]], seg=16)
    K.cyl(W * 0.25, D/2, h - 0.045, 0.028, 0.056, P["paint_white"], seg=16)
    K.box(W * 0.1, D * 0.22, h + 0.002, W * 0.85, D * 0.235, h + 0.016, P["oak"], bev=0.004)
    hz = f.get("_ceiling", 3.6)
    K.box(W * 0.15, D/2 - 0.04, h + 0.9, W * 0.85, D/2 + 0.04, h + 0.95, P["metal_dark"], bev=0.004)
    for u in (W * 0.15 + 0.05, W * 0.85 - 0.05): K.cyl(u, D/2, h + 0.95, 0.002, hz - h - 0.95, P["steel"], seg=6)
    for u in (W * 0.25, W * 0.5, W * 0.75):
        K.cyl(u, D/2, h + 0.72, 0.17, 0.18, P["metal_dark"], seg=32, r2=0.06)
        K.cyl(u, D/2, h + 0.715, 0.15, 0.006, P["led_res"], seg=32)
        K.light("spot", u, D/2, h + 0.7, power=25, k=3000, size=1.4, group="pendant")

def coffee_counter(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, 0.1, W, D - 0.02, h - 0.03, P["walnut"], bev=0.003)
    K.box(0, 0, 0, W, D - 0.07, 0.1, P["black"])
    for i in range(1, 5): groove_u(K, P, i * W / 5, D - 0.02, 0.12, h - 0.05)
    K.box(0, 0, h - 0.03, W, D, h, P["marble"], bev=0.003)
    K.box(0.2, 0.05, h, 0.75, 0.48, h + 0.45, P["steel"], bev=0.02, seg=3)
    K.box(0.25, 0.42, h + 0.18, 0.7, 0.5, h + 0.22, P["chrome"], bev=0.005)
    K.cyl(0.95, 0.25, h, 0.09, 0.32, P["black"], seg=24)
    K.cyl(0.95, 0.25, h + 0.32, 0.07, 0.12, P["glass_tint"], seg=24, r2=0.05)
    K.box(W - 0.75, 0.05, h, W - 0.35, 0.4, h + 0.5, P["paint_white"], bev=0.01)
    K.box(W - 0.7, 0.38, h + 0.12, W - 0.4, 0.41, h + 0.3, P["black"], bev=0.004)
    for i in range(6): K.cyl(1.25 + i * 0.1, 0.3, h, 0.04, 0.09, P["ceramic"], seg=20)
    K.box(1.95, 0.08, h, 2.25, 0.35, h + 0.008, P["walnut"], bev=0.003)
    K.box(0.1, 0, 1.55, W - 0.1, 0.25, 1.59, P["oak"], bev=0.004)
    K.box(0.15, 0.17, 1.545, W - 0.15, 0.2, 1.55, P["led_res"], bev=0)
    K.light("area", W/2, 0.18, 1.54, power=12, size=(W - 0.3, 0.03), k=3000, down=True, group="kitchen")
    for i in range(5): vase(K, P, 0.4 + i * 0.5, 0.12, 1.59, h=0.18, r=0.05, mat=["ceramic", "terracotta", "charcoal"][i % 3])

def tv_unit(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0.02, 0.18, W, D, h - 0.05, P["oak"], bev=0.004)
    K.box(0.05, 0.05, 0.17, W - 0.05, 0.08, 0.18, P["led_res"], bev=0)
    for i in (1, 2): groove_u(K, P, i * W / 3, D, 0.19, h - 0.06)
    tw = min(0.98, W/2 - 0.02); z0 = 1.0
    if win_over(f, 0, W, 0.3):                         # glazing behind: TV stands on the console, top under 1.45 m
        z0 = h + 0.06; tw = min(tw, (1.45 - z0) / 1.15)
        K.box(W/2 - 0.15, 0.08, h - 0.05, W/2 + 0.15, 0.24, h - 0.04 + 0.012, P["metal_dark"], bev=0.004)
        K.box(W/2 - 0.03, 0.12, h - 0.04, W/2 + 0.03, 0.15, z0 + 0.1, P["metal_dark"], bev=0.004)
        K.box(W/2 - tw, 0.15, z0, W/2 + tw, 0.19, z0 + tw * 1.15, P["black"], bev=0.004)
        K.box(W/2 - tw + 0.01, 0.1895, z0 + 0.01, W/2 + tw - 0.01, 0.191, z0 + tw * 1.15 - 0.01, P["screen_off"], bev=0)
    else:
        K.box(W/2 - tw, 0.0, z0, W/2 + tw, 0.04, z0 + tw * 1.15, P["black"], bev=0.004)
        K.box(W/2 - tw + 0.01, 0.0395, z0 + 0.01, W/2 + tw - 0.01, 0.041, z0 + tw * 1.15 - 0.01, P["screen_off"], bev=0)
    K.box(W * 0.2, D * 0.25, h - 0.05, W * 0.2 + 0.3, D * 0.25 + 0.2, h + 0.03, P["paint_white"], bev=0.01)
    for du in (0.0, 0.18): K.box(W * 0.65 + du, D * 0.35, h - 0.05, W * 0.65 + du + 0.15, D * 0.35 + 0.1, h - 0.01, P["charcoal"], bev=0.015, seg=3)

def arcade(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0.03, 0.03, 0, W - 0.03, D - 0.05, 0.9, P["charcoal"], bev=0.01)
    K.hexa([(0.03, 0.03, 0.9), (W - 0.03, 0.03, 0.9), (W - 0.03, D - 0.05, 0.9), (0.03, D - 0.05, 0.9),
            (0.03, 0.03, h - 0.25), (W - 0.03, 0.03, h - 0.25), (W - 0.03, D * 0.45, h - 0.25), (0.03, D * 0.45, h - 0.25)],
           P["charcoal"], bev=0.008)
    K.box(0.03, 0.03, h - 0.25, W - 0.03, D * 0.45, h, P["charcoal"], bev=0.008)
    K.box(0.06, D * 0.45, h - 0.22, W - 0.06, D * 0.452, h - 0.03, P["led_office"], bev=0)
    K.hexa([(0.06, D - 0.06, 0.95), (W - 0.06, D - 0.06, 0.95), (W - 0.06, D - 0.058, 0.95), (0.06, D - 0.058, 0.95),
            (0.06, D * 0.47, h - 0.3), (W - 0.06, D * 0.47, h - 0.3), (W - 0.06, D * 0.472, h - 0.3), (0.06, D * 0.472, h - 0.3)],
           P["screen_on"], bev=0)
    K.box(0.02, D - 0.24, 0.85, W - 0.02, D - 0.01, 0.92, P["black"], bev=0.008)
    for u in (0.18, W - 0.22):
        K.cyl(u, D - 0.12, 0.92, 0.008, 0.06, P["chrome"], seg=8); K.cyl(u, D - 0.12, 0.98, 0.022, 0.03, P["terracotta"], seg=16)
        for k in range(3): K.cyl(u + 0.07 + k * 0.035 - (0.2 if u > W/2 else 0), D - 0.14, 0.92, 0.014, 0.012, P["brass"], seg=12)

def bistro_table(K, P, f):
    W, D, h = K.W, K.D, f["h"]; cu, cv = W/2, D/2
    K.cyl(cu, cv, 0, 0.2, 0.02, P["metal_dark"], seg=32)
    K.cyl(cu, cv, 0.02, 0.025, h - 0.05, P["metal_dark"], seg=16)
    K.cyl(cu, cv, h - 0.03, min(W, D) * 0.3, 0.03, P["marble"], seg=40)
    for (du, dv) in ((-1, -1), (1, 1)):
        su, sv = cu + du * (W/2 - 0.14), cv + dv * (D/2 - 0.14)
        K.cyl(su, sv, 0, 0.12, 0.015, P["metal_dark"], seg=24); K.cyl(su, sv, 0.015, 0.018, 0.43, P["metal_dark"], seg=12)
        K.cyl(su, sv, 0.44, 0.12, 0.04, P["leather"], seg=28)
    K.cyl(cu - 0.05, cv, h, 0.04, 0.09, P["ceramic"], seg=20); K.cyl(cu + 0.08, cv + 0.05, h, 0.08, 0.012, P["ceramic"], seg=24)

def treadmill(K, P, f):
    """Running direction along the long side; console at the end nearest the back wall (v = 0)."""
    W, D, h = K.W, K.D, f["h"]
    if W > D:
        K.box(0.15, 0.08, 0, W - 0.05, D - 0.08, 0.2, P["charcoal"], bev=0.02, seg=3)
        K.box(0.25, 0.14, 0.2, W - 0.12, D - 0.14, 0.215, P["rubber"], bev=0.004)
        for v in (0.1, D - 0.12): K.box(0.05, v - 0.02, 0, 0.12, v + 0.02, 1.15, P["metal_dark"], bev=0.006)
        K.box(0.0, 0.08, 1.1, 0.2, D - 0.08, h - 0.02, P["black"], bev=0.01); K.box(0.2, 0.2, 1.15, 0.201, D - 0.2, h - 0.08, P["screen_on"], bev=0)
        return
    K.box(0.08, 0.15, 0, W - 0.08, D - 0.05, 0.2, P["charcoal"], bev=0.02, seg=3)
    K.box(0.14, 0.25, 0.2, W - 0.14, D - 0.12, 0.215, P["rubber"], bev=0.004)
    for u in (0.1, W - 0.12): K.box(u - 0.02, 0.05, 0, u + 0.02, 0.12, 1.15, P["metal_dark"], bev=0.006)
    for u in (0.1, W - 0.12): K.box(u - 0.02, 0.12, 0.95, u + 0.02, 0.55, 1.0, P["metal_dark"], bev=0.006)
    K.box(0.08, 0.0, 1.1, W - 0.08, 0.2, h - 0.02, P["black"], bev=0.01)
    K.box(0.18, 0.2, 1.15, W - 0.18, 0.201, h - 0.08, P["screen_on"], bev=0)

def spin_bike(K, P, f):
    W, D, h = K.W, K.D, f["h"]; cu = W/2
    if W > D:   # draw along v regardless: use the longer side for the bike length
        pass
    L = max(W, D)
    for v in (0.12, D - 0.12): K.box(cu - 0.24, v - 0.04, 0, cu + 0.24, v + 0.04, 0.05, P["metal_dark"], bev=0.008)
    K.cyl(cu - 0.025, D * 0.28, 0.32, 0.24, 0.05, P["chrome"], seg=40, axis="u")
    K.box(cu - 0.03, D * 0.15, 0.05, cu + 0.03, D * 0.85, 0.11, P["charcoal"], bev=0.01)
    K.hexa([(cu - 0.03, D * 0.6, 0.05), (cu + 0.03, D * 0.6, 0.05), (cu + 0.03, D * 0.66, 0.05), (cu - 0.03, D * 0.66, 0.05),
            (cu - 0.03, D * 0.66, 0.85), (cu + 0.03, D * 0.66, 0.85), (cu + 0.03, D * 0.72, 0.85), (cu - 0.03, D * 0.72, 0.85)], P["charcoal"], bev=0.01)
    K.box(cu - 0.1, D * 0.6, 0.85, cu + 0.1, D * 0.86, 0.92, P["black"], bev=0.03, seg=3)
    K.hexa([(cu - 0.03, D * 0.26, 0.3), (cu + 0.03, D * 0.26, 0.3), (cu + 0.03, D * 0.32, 0.3), (cu - 0.03, D * 0.32, 0.3),
            (cu - 0.03, D * 0.14, 0.98), (cu + 0.03, D * 0.14, 0.98), (cu + 0.03, D * 0.2, 0.98), (cu - 0.03, D * 0.2, 0.98)], P["charcoal"], bev=0.01)
    K.box(cu - 0.22, D * 0.06, 0.98, cu + 0.22, D * 0.2, h - 0.02, P["rubber"], bev=0.02, seg=3)
    K.box(cu - 0.07, D * 0.11, h - 0.04, cu + 0.07, D * 0.14, h, P["screen_on"], bev=0.004)
    for s in (-1, 1): K.box(cu + s * 0.1 - 0.04, D * 0.4, 0.3 + s * 0.08, cu + s * 0.1 + 0.04, D * 0.48, 0.32 + s * 0.08, P["black"], bev=0.006)

def dumbbell_rack(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    for u in (0.04, W - 0.08):
        K.box(u, 0.05, 0, u + 0.04, D - 0.05, 0.04, P["metal_dark"], bev=0.004)
        K.hexa([(u, D * 0.2, 0.04), (u + 0.04, D * 0.2, 0.04), (u + 0.04, D * 0.8, 0.04), (u, D * 0.8, 0.04),
                (u, D * 0.35, h), (u + 0.04, D * 0.35, h), (u + 0.04, D * 0.65, h), (u, D * 0.65, h)], P["metal_dark"], bev=0.004)
    n = max(3, int((W - 0.2) / 0.24))
    for tier, (z, v) in enumerate(((0.42, D * 0.6), (0.78, D * 0.42))):
        K.box(0.08, v - 0.08, z - 0.03, W - 0.08, v + 0.08, z, P["metal_dark"], bev=0.004)
        for i in range(n):
            u = 0.2 + i * (W - 0.4) / max(1, n - 1); r = max(0.035, 0.07 - 0.004 * i - tier * 0.012)
            for sgn in (-1, 1): K.cyl(u + sgn * 0.06 - 0.02, v, z + r, r, 0.04, P["black"], seg=20, axis="u")
            K.cyl(u - 0.06, v, z + r, 0.014, 0.12, P["chrome"], seg=10, axis="u")

def weight_bench(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    for u in (0.1, W - 0.1): K.box(u - 0.03, 0.02, 0, u + 0.03, D - 0.02, 0.04, P["metal_dark"], bev=0.004)
    for u in (0.15, W - 0.15): K.box(u - 0.025, D/2 - 0.025, 0.04, u + 0.025, D/2 + 0.025, h - 0.08, P["metal_dark"], bev=0.004)
    K.box(0.02, 0.06, h - 0.08, W - 0.02, D - 0.06, h - 0.06, P["metal_dark"], bev=0.004)
    K.box(0.0, 0.04, h - 0.06, W, D - 0.04, h, P["black"], bev=0.025, seg=3)

def bookshelf(K, P, f):
    W, D, h = K.W, K.D, f["h"]; t = 0.025
    K.box(0, 0, 0, t, D, h, P["oak"]); K.box(W - t, 0, 0, W, D, h, P["oak"]); K.box(t, 0, 0, W - t, 0.012, h, P["oak"])
    n = 5
    for i in range(n + 1):
        z = min(h - t, i * (h - t) / n); K.box(t, 0, z, W - t, D, z + t, P["oak"], bev=0.002)
    for i in range(n):
        z = i * (h - t) / n + t
        u = t + 0.02
        while u < W - t - 0.3:
            k = int(u * 37 + i * 11) % 5
            if k == 4:
                vase(K, P, u + 0.08, D * 0.5, z, h=0.18, r=0.05, mat="ceramic"); u += 0.22; continue
            books(K, P, u, 0.03, z, n=3 + k % 3, w=0.22 + 0.03 * (k % 2)); u += 0.16 + 0.03 * k

def side_table(K, P, f):
    W, D, h = K.W, K.D, f["h"]; cu, cv = W/2, D/2; r = min(W, D) / 2 - 0.01
    K.cyl(cu, cv, 0, r * 0.55, 0.02, P["brass"], seg=32); K.cyl(cu, cv, 0.02, 0.02, h - 0.04, P["brass"], seg=12)
    K.cyl(cu, cv, h - 0.02, r, 0.02, P["walnut"], seg=40)
    table_lamp(K, P, cu, cv, h, k=2700)

def lockers(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, 0, W, D - 0.05, 0.1, P["black"])
    n = max(2, int(W / 0.4))
    for i in range(n):
        u0, u1 = i * W / n + 0.004, (i + 1) * W / n - 0.004
        sills = [sill for a, b, sill, head in f.get("_windows", []) if a < u1 + 0.3 and b > u0 - 0.3 and sill < h]
        top = min([h] + [s - 0.05 for s in sills])     # under (and 0.3 m beside) a window: low locker, window stays clear
        K.box(u0, 0, 0.1, u1, D - 0.012, top, P["sage"] if i % 2 else P["oak"], bev=0.003)
        groove_z(K, P, 0.1 + (top - 0.1) / 2, D - 0.012, u0 + 0.01, u1 - 0.01)
        for z in (0.1 + (top - 0.1) * 0.25, 0.1 + (top - 0.1) * 0.75):
            K.box(u1 - 0.06, D - 0.012, z - 0.04, u1 - 0.045, D, z + 0.04, P["brass"], bev=0.002)

# ------------------------------------------------------------------ roof garden (Phase 4)
def water_feature(K, P, f):
    W, D, h = K.W, K.D, f["h"]; e = 0.12
    K.box(0, 0, 0, W, e, h, P["stone"], bev=0.01); K.box(0, D - e, 0, W, D, h, P["stone"], bev=0.01)
    K.box(0, e, 0, e, D - e, h, P["stone"], bev=0.01); K.box(W - e, e, 0, W, D - e, h, P["stone"], bev=0.01)
    K.box(e, e, 0, W - e, D - e, 0.05, P["black"], bev=0)
    K.box(e, e, 0.05, W - e, D - e, h - 0.06, P["water"], bev=0)
    K.box(W/2 - 0.25, D - e - 0.06, h - 0.03, W/2 + 0.25, D - e + 0.02, h - 0.01, P["steel"], bev=0.002)   # weir lip
    for u in (W * 0.25, W * 0.75): K.light("point", u, D/2, 0.1, power=6, radius=0.04, k=3000, group="landscape")

def bench(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    for u in (0.15, W - 0.35): K.box(u, 0.03, 0, u + 0.2, D - 0.03, h - 0.06, P["concrete"], bev=0.008)
    n = 6
    for i in range(n):
        v0 = 0.01 + i * (D - 0.02) / n; K.box(0, v0 + 0.004, h - 0.06, W, v0 + (D - 0.02) / n - 0.004, h, P["deck"], bev=0.004)
    K.box(0.4, 0.03, 0.02, W - 0.4, 0.05, 0.04, P["led_res"], bev=0)
    K.light("area", W/2, 0.06, 0.03, power=4, size=(W - 0.8, 0.02), k=2700, down=True, group="landscape")

def pavilion_roof(K, P, f):
    """Pergola roof only (beams + louvres in the top 0.35 m); the four posts are separate PAVILION_POST items."""
    W, D, h = K.W, K.D, f["h"]; z0 = h - 0.35
    for v in (0.0, D - 0.12): K.box(0, v, z0, W, v + 0.12, h, P["metal_dark"], bev=0.006)
    for u in (0.0, W - 0.12): K.box(u, 0, z0, u + 0.12, D, h, P["metal_dark"], bev=0.006)
    n = int(W / 0.22)
    for i in range(1, n):
        u = i * W / n; K.box(u - 0.025, 0.12, z0 + 0.08, u + 0.025, D - 0.12, h - 0.02, P["deck"], bev=0.004)
    K.box(W/2 - 0.3, D/2 - 0.3, z0 - 0.04, W/2 + 0.3, D/2 + 0.3, z0, P["metal_dark"], bev=0.01)
    K.cyl(W/2, D/2, z0 - 0.045, 0.2, 0.005, P["led_res"], seg=32)
    K.light("area", W/2, D/2, z0 - 0.05, power=40, size=(0.5, 0.5), k=2700, down=True, group="landscape")

def pavilion_post(K, P, f):
    W, D, h = K.W, K.D, f["h"]
    K.box(0, 0, 0.06, W, D, h - 0.35, P["metal_dark"], bev=0.006)
    K.box(0, 0, 0, W, D, 0.06, P["concrete"], bev=0.004)

def outdoor_set(K, P, f):
    """Outdoor sofa (teak frame, linen cushions) along the back + low table in front (table=False: sofa only, full depth)."""
    W, D, h = K.W, K.D, f["h"]
    sd = min(0.75, D) if f.get("table") is False else min(0.75, D * 0.62)
    K.box(0, 0, 0, W, sd, 0.1, P["deck"], bev=0.006)
    K.box(0, 0, 0.1, 0.08, sd, 0.6, P["deck"], bev=0.006); K.box(W - 0.08, 0, 0.1, W, sd, 0.6, P["deck"], bev=0.006)
    K.box(0.08, 0, 0.1, W - 0.08, 0.1, h, P["deck"], bev=0.006)
    n = 3; cw = (W - 0.16) / n
    for i in range(n):
        u0 = 0.08 + i * cw + 0.005; u1 = u0 + cw - 0.01
        K.box(u0, 0.1, 0.1, u1, sd - 0.02, 0.26, P["linen"], bev=0.04, seg=4)
        K.hexa([(u0, 0.1, 0.26), (u1, 0.1, 0.26), (u1, 0.28, 0.26), (u0, 0.28, 0.26),
                (u0, 0.1, h - 0.04), (u1, 0.1, h - 0.04), (u1, 0.22, h - 0.04), (u0, 0.22, h - 0.04)], P["linen"], bev=0.05, seg=4)
    tv0 = sd + 0.06
    if D - tv0 > 0.2 and f.get("table") is not False:
        K.box(W * 0.3, tv0, 0.0, W * 0.7, D, 0.38, P["deck"], bev=0.006)
        K.box(W * 0.3, tv0, 0.38, W * 0.7, D, 0.4, P["stone"], bev=0.004)
        vase(K, P, W * 0.6, (tv0 + D) / 2, 0.4, h=0.2, r=0.06, mat="terracotta")

def planter_box(K, P, f):
    """Planter shell (fibre-stone) + soil; the plants are vegetation instances placed by the floor builder."""
    W, D, h = K.W, K.D, f["h"]; t = 0.05
    K.box(0, 0, 0, W, t, h, P["fiberstone"], bev=0.006); K.box(0, D - t, 0, W, D, h, P["fiberstone"], bev=0.006)
    K.box(0, t, 0, t, D - t, h, P["fiberstone"], bev=0.006); K.box(W - t, t, 0, W, D - t, h, P["fiberstone"], bev=0.006)
    K.box(t, t, 0, W - t, D - t, h - 0.06, P["soil"], bev=0)

BUILDERS = {
    "BED_DOUBLE": bed_double, "NIGHTSTAND": nightstand, "WARDROBE": wardrobe, "HANGING_CLOSET": hanging_closet,
    "STORAGE_CABINET": storage_cabinet, "SHOE_CABINET": shoe_cabinet, "SOFA_MAIN": sofa_main, "SOFA_CHAISE": sofa_chaise,
    "TV_CONSOLE": tv_console, "DESK_SET": desk_set, "FRIDGE": fridge, "TALL_CABINET": tall_cabinet,
    "SINK_COUNTER": sink_counter, "COOKTOP_COUNTER": cooktop_counter, "TOILET": toilet, "VANITY": vanity, "SHOWER": shower,
    "DESK": office_desk, "CHAIR": task_chair, "MEETING_TABLE": meeting_table, "DISPLAY": display, "SOFA": sofa_main,
    "COFFEE_TABLE": coffee_table_fallback, "HIGH_TABLE": high_table, "WHITEBOARD": whiteboard,
    "KITCHEN_COUNTER": kitchen_counter, "WC_FIXTURES": wc_fixtures, "PRINTER": printer, "TERRACE_SPOT": terrace_chair,
    "RECEPTION_DESK": reception_desk, "CHECKIN_KIOSK": checkin_kiosk, "SERVICE_COUNTER": service_counter,
    "BILLIARD_TABLE": billiard_table, "COFFEE_COUNTER": coffee_counter, "TV_UNIT": tv_unit, "ARCADE": arcade,
    "BISTRO_TABLE": bistro_table, "TREADMILL": treadmill, "SPIN_BIKE": spin_bike, "DUMBBELL_RACK": dumbbell_rack,
    "WEIGHT_BENCH": weight_bench, "BOOKSHELF": bookshelf, "SIDE_TABLE": side_table, "LOCKERS": lockers,
    "WATER_FEATURE": water_feature, "BENCH": bench, "PAVILION_POSTS": pavilion_roof, "PAVILION_POST": pavilion_post,
    "OUTDOOR_SET": outdoor_set, "PLANTER_BOX": planter_box,
}
