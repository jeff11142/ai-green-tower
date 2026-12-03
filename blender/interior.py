# 室內設計：隔間平面與細緻家具（由 build_office.py 以 exec(..., globals()) 載入，共用 A、person、U 等）
# 座標為 Blender 公尺；+y 為北。所有家具以「區域座標框」擺放：u 向右、v 向前（使用者面對的方向）。

WALL_H = 2.8

def interior_materials():
    mat("wall", (0.93, 0.93, 0.91), 0.85)
    mat("door_red", (0.60, 0.07, 0.06), 0.45)
    mat("door_blue", (0.09, 0.22, 0.48), 0.45)
    mat("alu", (0.74, 0.75, 0.77), 0.35, 0.8)
    mat("door_handle", (0.74, 0.75, 0.77), 0.3, 0.85)      # part of the (movable) door leaf
    mat("plastic_dark", (0.07, 0.07, 0.08), 0.45)
    mat("book1", (0.55, 0.11, 0.09), 0.6)
    mat("book2", (0.11, 0.24, 0.48), 0.6)
    mat("book3", (0.80, 0.58, 0.14), 0.6)
    mat("book4", (0.10, 0.42, 0.42), 0.6)
    mat("art1", (0.86, 0.47, 0.25), 0.6)
    mat("art2", (0.24, 0.50, 0.70), 0.6)
    mat("terracotta", (0.62, 0.33, 0.20), 0.8)
    mat("ceramic", (0.95, 0.95, 0.94), 0.2)
    mat("paper", (0.96, 0.96, 0.93), 0.7)
    mat("whiteboard", (0.97, 0.97, 0.97), 0.12)
    mat("rug", (0.52, 0.55, 0.57), 0.95)
    mat("fabric_teal", (0.13, 0.36, 0.40), 0.9)
    mat("fabric_mustard", (0.78, 0.54, 0.14), 0.9)
    mat("fabric_grey", (0.52, 0.53, 0.55), 0.9)
    mat("fabric_blue", (0.17, 0.27, 0.48), 0.9)

BOOKS = ["book1", "book2", "book3", "book4", "white", "paper"]

def rot_of(fx, fy):
    return math.atan2(-fx, fy)

class Lf:
    """Local frame at (x, y, z) facing (fx, fy): u = right, v = forward."""
    def __init__(s, g, x, y, z, fx=0.0, fy=1.0):
        s.g, s.x, s.y, s.z = g, x, y, z
        s.r = rot_of(fx, fy); s.c, s.s = math.cos(s.r), math.sin(s.r)
    def p(s, u, v):
        return (s.x + u*s.c - v*s.s, s.y + u*s.s + v*s.c)
    def d(s, fu, fv):
        return (fu*s.c - fv*s.s, fu*s.s + fv*s.c)
    def box(s, m, u0, v0, z0, u1, v1, z1):
        cx, cy = s.p((u0 + u1)/2, (v0 + v1)/2)
        A.rbox(s.g, m, cx, cy, s.z + min(z0, z1), abs(u1 - u0), abs(v1 - v0), abs(z1 - z0), s.r)
    def cyl(s, m, u, v, z0, z1, r, n=12, r1=None, smooth=True):
        cx, cy = s.p(u, v)
        A.prism(s.g, m, cx, cy, s.z + z0, s.z + z1, r, n, r1, smooth)
    def blob(s, m, u, v, zc, sx, sy, sz, sub=1, jit=0.12):
        cx, cy = s.p(u, v)
        A.blob(s.g, m, cx, cy, s.z + zc, sx, sy, sz, sub, jit)
    def who(s, u, v, fu, fv, pose, act, seat=0.52):
        x, y = s.p(u, v); dx, dy = s.d(fu, fv)
        person(s.g, x, y, s.z, dx, dy, pose, act, seat)
    def sub(s, u, v, fu=0.0, fv=1.0):
        x, y = s.p(u, v); dx, dy = s.d(fu, fv)
        return Lf(s.g, x, y, s.z, dx, dy)

# ------------------------------------------------------------------ walls
def wall(g, z, ax, ay, bx, by, doors=(), t=0.12, h=WALL_H, m="wall", door_m="door_red", swing=1):
    """Axis-aligned partition from (ax, ay) to (bx, by). doors = [(offset along wall, width)]."""
    horiz = abs(by - ay) < 1e-6
    o = min(ax, bx) if horiz else min(ay, by)
    L = abs(bx - ax) if horiz else abs(by - ay)
    def seg(mm, s0, s1, z0, z1, tt=t):
        if s1 - s0 < 0.01: return
        if horiz: A.box(g, mm, o + s0, ay - tt/2, z + z0, o + s1, ay + tt/2, z + z1)
        else: A.box(g, mm, ax - tt/2, o + s0, z + z0, ax + tt/2, o + s1, z + z1)
    cur = 0.0
    for (dd, w) in sorted(doors):
        seg(m, cur, dd, 0, h); cur = dd + w
    seg(m, cur, L, 0, h)
    for (dd, w) in doors:
        seg(m, dd, dd + w, 2.15, h)
        seg("frame", dd - 0.05, dd, 0, 2.15, t + 0.03); seg("frame", dd + w, dd + w + 0.05, 0, 2.15, t + 0.03)
        seg("frame", dd - 0.05, dd + w + 0.05, 2.1, 2.15, t + 0.03)
        # open door leaf, hinged at the start of the opening
        e = (1, 0) if horiz else (0, 1); n = (0, swing) if horiz else (swing, 0)
        a = math.radians(U(65, 100))
        hx = (o + dd, ay) if horiz else (ax, o + dd)
        dx, dy = e[0]*math.cos(a) + n[0]*math.sin(a), e[1]*math.cos(a) + n[1]*math.sin(a)
        lw = w - 0.06
        cx, cy = hx[0] + dx*lw/2, hx[1] + dy*lw/2
        A.rbox(g, door_m, cx, cy, z + 0.01, lw, 0.045, 2.08, math.atan2(dy, dx))
        kx, ky = hx[0] + dx*(lw - 0.08), hx[1] + dy*(lw - 0.08)
        A.rbox(g, "door_handle", kx, ky, z + 1.0, 0.14, 0.09, 0.03, math.atan2(dy, dx))

def glass_wall(g, z, ax, ay, bx, by, doors=(), h=WALL_H, step=1.2):
    horiz = abs(by - ay) < 1e-6
    o = min(ax, bx) if horiz else min(ay, by)
    L = abs(bx - ax) if horiz else abs(by - ay)
    def seg(mm, s0, s1, z0, z1, tt):
        if s1 - s0 < 0.01: return
        if horiz: A.box(g, mm, o + s0, ay - tt/2, z + z0, o + s1, ay + tt/2, z + z1)
        else: A.box(g, mm, ax - tt/2, o + s0, z + z0, ax + tt/2, o + s1, z + z1)
    cur = 0.0
    for (dd, w) in sorted(doors):
        seg("glass", cur, dd, 0.05, h - 0.05, 0.02); cur = dd + w
    seg("glass", cur, L, 0.05, h - 0.05, 0.02)
    cur = 0.0
    for (dd, w) in sorted(doors):
        seg("frame", cur, dd, 0, 0.06, 0.07); cur = dd + w
    seg("frame", cur, L, 0, 0.06, 0.07); seg("frame", 0, L, h - 0.06, h, 0.07)
    n = max(1, round(L/step))
    for i in range(n + 1):
        sp = L*i/n
        if any(dd - 0.01 < sp < dd + w + 0.01 for dd, w in doors): continue
        seg("frame", sp - 0.025, sp + 0.025, 0, h, 0.07)
    for (dd, w) in doors:
        seg("frame", dd - 0.03, dd, 0, h, 0.08); seg("frame", dd + w, dd + w + 0.03, 0, h, 0.08)
        seg("frame", dd, dd + w, 2.12, 2.18, 0.08)
        seg("glass", dd, dd + w, 2.18, h - 0.05, 0.02)

def patch(g, z, r, m):
    A.box(g, m, r[0], r[1], z, r[2], r[3], z + 0.012)

# ------------------------------------------------------------------ furniture
def office_chair(g, x, y, z, fx, fy, m="fabric"):
    L = Lf(g, x, y, z, fx, fy)
    for i in range(5):
        a = L.r + i*math.tau/5
        A.rbox(g, "plastic_dark", x + math.cos(a)*0.15, y + math.sin(a)*0.15, z + 0.05, 0.3, 0.045, 0.04, a)
        A.prism(g, "plastic_dark", x + math.cos(a)*0.29, y + math.sin(a)*0.29, z, z + 0.05, 0.03, 6)
    L.cyl("alu", 0, 0, 0.09, 0.42, 0.025, 8)
    L.box(m, -0.25, -0.22, 0.42, 0.25, 0.25, 0.5)
    L.box("plastic_dark", -0.03, -0.3, 0.42, 0.03, -0.24, 0.62)
    L.box(m, -0.23, -0.31, 0.58, 0.23, -0.24, 1.04)
    for su in (-1, 1):
        L.box("plastic_dark", su*0.27 - 0.018, -0.03, 0.47, su*0.27 + 0.018, 0.0, 0.64)
        L.box("plastic_dark", su*0.27 - 0.03, -0.15, 0.64, su*0.27 + 0.03, 0.12, 0.67)

def side_chair(g, x, y, z, fx, fy, m="fabric_grey"):
    L = Lf(g, x, y, z, fx, fy)
    for su in (-0.2, 0.2):
        for sv in (-0.2, 0.2):
            L.box("alu", su - 0.015, sv - 0.015, 0, su + 0.015, sv + 0.015, 0.44)
    L.box(m, -0.23, -0.23, 0.44, 0.23, 0.23, 0.5)
    L.box(m, -0.22, -0.26, 0.5, 0.22, -0.21, 0.88)

ACT_DESK2 = ["專注寫程式", "整理資料報表", "視訊會議中", "撰寫企劃書", "檢查設計稿", "回覆郵件", "調整 AI 提示詞", "審查程式碼"]

def work_desk(g, x, y, z, fx, fy, top="white", w=1.56, occupied=0.75, dual=None, chair_m=None):
    """Desk centre (x, y); the user sits on the -v side facing +v."""
    L = Lf(g, x, y, z, fx, fy)
    hw = w/2
    L.box(top, -hw, -0.39, 0.71, hw, 0.39, 0.75)
    for su in (-hw + 0.04, hw - 0.08):
        L.box("alu", su, -0.36, 0.0, su + 0.04, -0.32, 0.71); L.box("alu", su, 0.32, 0.0, su + 0.04, 0.36, 0.71)
        L.box("alu", su, -0.36, 0.0, su + 0.04, 0.36, 0.04)
    L.box("wall", -hw + 0.1, 0.33, 0.32, hw - 0.1, 0.355, 0.71)
    L.box("white", hw - 0.5, -0.2, 0.0, hw - 0.1, 0.3, 0.6)
    for zz in (0.2, 0.4):
        L.box("frame", hw - 0.48, -0.206, zz, hw - 0.12, -0.2, zz + 0.012)
    dual = random.random() < 0.35 if dual is None else dual
    for mu in ((-0.33, 0.33) if dual else (0.0,)):
        L.box("plastic_dark", mu - 0.11, 0.13, 0.75, mu + 0.11, 0.27, 0.762)
        L.box("plastic_dark", mu - 0.022, 0.21, 0.762, mu + 0.022, 0.235, 1.0)
        L.box("plastic_dark", mu - 0.3, 0.17, 0.93, mu + 0.3, 0.2, 1.29)
        L.box("screen", mu - 0.285, 0.165, 0.945, mu + 0.285, 0.17, 1.275)
    L.box("white", -0.22, -0.3, 0.75, 0.22, -0.16, 0.765)
    L.box("white", 0.3, -0.27, 0.75, 0.36, -0.19, 0.77)
    r = random.random()
    if r < 0.4:
        L.cyl("ceramic", -0.58, -0.08, 0.75, 0.85, 0.04, 10)
        L.box("paper", -hw + 0.08, -0.3, 0.75, -hw + 0.38, -0.02, 0.756)
    elif r < 0.7:
        L.cyl("terracotta", hw - 0.2, 0.22, 0.75, 0.86, 0.065, 10, 0.05)
        L.blob(random.choice(["leaf2", "leaf3"]), hw - 0.2, 0.22, 0.95, 0.11, 0.11, 0.12)
    else:
        L.box("plastic_dark", -hw + 0.1, -0.3, 0.75, -hw + 0.46, -0.06, 0.765)    # laptop base
        L.box("plastic_dark", -hw + 0.1, -0.06, 0.765, -hw + 0.46, -0.04, 0.99)   # laptop lid
    cx, cy = L.p(0, -0.75)
    office_chair(g, cx, cy, z, *L.d(0, 1), chair_m or random.choice(["fabric", "fabric", "fabric_grey", "fabric_blue"]))
    if random.random() < occupied:
        L.who(0, -0.72, 0, 1, "type", random.choice(ACT_DESK2))

def desk_pod(g, cx, cy, z, n=3, top="white"):
    """2 x n desks back to back along x with a fabric divider."""
    for i in range(n):
        x = cx + (i - (n - 1)/2)*1.6
        work_desk(g, x, cy - 0.39, z, 0, 1, top)
        work_desk(g, x, cy + 0.39, z, 0, -1, top)
    A.box(g, "fabric_green", cx - 0.8*n, cy - 0.025, z + 0.75, cx + 0.8*n, cy + 0.025, z + 1.15)
    A.box(g, "alu", cx - 0.8*n, cy - 0.03, z + 1.15, cx + 0.8*n, cy + 0.03, z + 1.17)

def bookcase(g, x, y, z, fx, fy, w=1.8, h=2.0, d=0.38, m="white", fill=0.85):
    """Back against the wall; opening faces (fx, fy)."""
    L = Lf(g, x, y, z, fx, fy)
    hw = w/2
    L.box(m, -hw, -d/2, 0, -hw + 0.03, d/2, h); L.box(m, hw - 0.03, -d/2, 0, hw, d/2, h)
    L.box(m, -hw, -d/2, 0, hw, -d/2 + 0.02, h)
    nsh = max(3, int(h/0.38))
    for i in range(nsh + 1):
        zz = 0.05 + i*(h - 0.08)/nsh
        L.box(m, -hw, -d/2, zz - 0.025, hw, d/2, zz)
        if i == nsh: break
        u = -hw + 0.05; top = (h - 0.08)/nsh - 0.06
        while u < hw - 0.08:
            if random.random() > fill:
                u += U(0.1, 0.3); continue
            if random.random() < 0.15:                      # binder box / ornament
                bw = U(0.18, 0.3)
                if u + bw > hw - 0.05: break
                L.box(random.choice(["white", "book2", "plastic_dark"]), u, -d/2 + 0.04, zz, u + bw, d/2 - 0.04, zz + top*U(0.45, 0.7))
                u += bw + 0.02; continue
            bw = U(0.025, 0.05); bh = top*U(0.7, 0.98)
            if u + bw > hw - 0.05: break
            L.box(random.choice(BOOKS), u, -d/2 + 0.05, zz, u + bw, d/2 - 0.03, zz + bh)
            u += bw + 0.003
    if random.random() < 0.5:
        L.cyl("terracotta", hw - 0.2, 0, h, h + 0.14, 0.08, 10, 0.065)
        L.blob("leaf2", hw - 0.2, 0, h + 0.24, 0.14, 0.14, 0.13)

def whiteboard(g, x, y, z, fx, fy, w=2.0, h=1.1, z0=0.95):
    """Mounted on a wall; (x, y) on the wall surface, (fx, fy) = into the room."""
    L = Lf(g, x, y, z, fx, fy)
    L.box("alu", -w/2, 0, z0, w/2, 0.03, z0 + h)
    L.box("whiteboard", -w/2 + 0.03, 0.03, z0 + 0.03, w/2 - 0.03, 0.035, z0 + h - 0.03)
    L.box("alu", -w/2 + 0.2, 0.03, z0 - 0.02, w/2 - 0.2, 0.09, z0 + 0.01)
    for i in range(random.randint(3, 6)):                  # marker scribbles
        u0 = U(-w/2 + 0.15, w/2 - 0.7); zz = z0 + U(0.2, h - 0.15)
        L.box(random.choice(["book2", "book1", "plastic_dark"]), u0, 0.035, zz, u0 + U(0.2, 0.6), 0.038, zz + 0.012)

def wall_tv(g, x, y, z, fx, fy, w=1.6, z0=1.05):
    L = Lf(g, x, y, z, fx, fy)
    L.box("plastic_dark", -w/2, 0, z0, w/2, 0.05, z0 + w*0.58)
    L.box("screen", -w/2 + 0.03, 0.05, z0 + 0.03, w/2 - 0.03, 0.055, z0 + w*0.58 - 0.03)

def poster(g, x, y, z, fx, fy, w=0.7, h=0.95, z0=1.25):
    L = Lf(g, x, y, z, fx, fy)
    L.box("plastic_dark", -w/2, 0, z0, w/2, 0.025, z0 + h)
    L.box("paper", -w/2 + 0.04, 0.025, z0 + 0.04, w/2 - 0.04, 0.028, z0 + h - 0.04)
    a, b = random.sample(["art1", "art2", "book3", "book4", "leaf2"], 2)
    L.box(a, -w/2 + 0.1, 0.028, z0 + h*0.45, w/2 - 0.1, 0.031, z0 + h - 0.1)
    L.box(b, -w/2 + 0.1, 0.028, z0 + 0.12, w/2*0.3, 0.031, z0 + h*0.4)

def plant(g, x, y, z, kind=None, s=1.0):
    kind = kind or random.choice(["tall", "snake", "round"])
    pot = random.choice(["white", "terracotta", "concrete_dark"])
    if kind == "tall":
        A.prism(g, pot, x, y, z, z + 0.48*s, 0.22*s, 14, 0.26*s)
        A.prism(g, "soil", x, y, z + 0.46*s, z + 0.48*s, 0.24*s, 14)
        A.prism(g, "bark", x, y, z + 0.48*s, z + 1.3*s, 0.025*s, 6, 0.018*s)
        for i in range(6):
            a = random.random()*math.tau; r = U(0.05, 0.22)*s
            A.blob(g, random.choice(["leaf1", "leaf2"]), x + math.cos(a)*r, y + math.sin(a)*r,
                   z + U(1.15, 1.85)*s, 0.24*s, 0.24*s, 0.2*s, 1, 0.25)
    elif kind == "snake":
        A.prism(g, pot, x, y, z, z + 0.4*s, 0.18*s, 12, 0.2*s)
        for i in range(9):
            a = random.random()*math.tau; r = U(0.02, 0.1)*s
            A.prism(g, random.choice(["leaf1", "leaf2", "leaf3"]), x + math.cos(a)*r, y + math.sin(a)*r,
                    z + 0.38*s, z + U(0.9, 1.35)*s, 0.035*s, 4, 0.004*s, False)
    else:
        A.prism(g, pot, x, y, z, z + 0.42*s, 0.24*s, 14, 0.2*s)
        A.blob(g, random.choice(["leaf2", "leaf3"]), x, y, z + 0.78*s, 0.4*s, 0.4*s, 0.38*s, 2, 0.12)

def sofa2(g, x, y, z, fx, fy, w=2.0, m="fabric_grey"):
    """Sofa whose sitters face (fx, fy)."""
    L = Lf(g, x, y, z, fx, fy)
    hw = w/2
    L.box("plastic_dark", -hw + 0.05, -0.38, 0, hw - 0.05, 0.4, 0.1)
    L.box(m, -hw, -0.42, 0.1, hw, 0.42, 0.3)
    n = max(1, round((w - 0.4)/0.75))
    cw = (w - 0.36)/n
    for i in range(n):
        u0 = -hw + 0.18 + i*cw
        L.box(m, u0 + 0.01, -0.22, 0.3, u0 + cw - 0.01, 0.4, 0.44)
        L.box(m, u0 + 0.02, -0.42, 0.44, u0 + cw - 0.02, -0.24, 0.85)
    for u0, u1 in ((-hw, -hw + 0.18), (hw - 0.18, hw)):      # armrests
        L.box(m, u0, -0.42, 0.1, u1, 0.42, 0.62)

def armchair(g, x, y, z, fx, fy, m="fabric_mustard"):
    sofa2(g, x, y, z, fx, fy, 0.95, m)

def low_table(g, x, y, z, w=1.1, d=0.6, top="wood_light"):
    A.box(g, top, x - w/2, y - d/2, z + 0.36, x + w/2, y + d/2, z + 0.4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            A.box(g, "plastic_dark", x + sx*(w/2 - 0.06) - 0.02, y + sy*(d/2 - 0.06) - 0.02, z,
                  x + sx*(w/2 - 0.06) + 0.02, y + sy*(d/2 - 0.06) + 0.02, z + 0.36)
    A.box(g, "paper", x - 0.25, y - 0.12, z + 0.4, x + 0.05, y + 0.1, z + 0.41)

def round_table(g, x, y, z, r=0.45, top="white", seats=3, act=None):
    A.prism(g, top, x, y, z + 0.72, z + 0.75, r, 24, smooth=False)
    A.prism(g, "plastic_dark", x, y, z + 0.02, z + 0.72, 0.035, 8)
    A.prism(g, "plastic_dark", x, y, z, z + 0.03, 0.25, 16)
    for i in range(seats):
        a = i*math.tau/seats + 0.4
        sx, sy = x + math.cos(a)*(r + 0.38), y + math.sin(a)*(r + 0.38)
        side_chair(g, sx, sy, z, x - sx, y - sy, random.choice(["fabric_teal", "fabric_mustard", "fabric_grey"]))
        if act and random.random() < 0.6:
            person_at(g, sx, sy, z, x, y, "talk", act, 0.47)

def rug(g, z, x0, y0, x1, y1, m="rug"):
    A.box(g, m, x0, y0, z, x1, y1, z + 0.012)

def filing_cabinet(g, x, y, z, fx, fy, w=0.8, h=1.1):
    L = Lf(g, x, y, z, fx, fy)
    L.box("white", -w/2, -0.3, 0, w/2, 0.3, h)
    n = 3
    for i in range(n):
        zz = 0.08 + i*(h - 0.1)/n
        L.box("frame", -w/2 + 0.04, 0.3, zz + 0.02, w/2 - 0.04, 0.305, zz + 0.03)
        L.box("alu", -0.1, 0.3, zz + (h - 0.1)/n*0.6, 0.1, 0.33, zz + (h - 0.1)/n*0.6 + 0.025)

def printer(g, x, y, z, fx, fy):
    L = Lf(g, x, y, z, fx, fy)
    L.box("white", -0.32, -0.3, 0, 0.32, 0.3, 0.75)
    L.box("fabric_grey", -0.32, -0.3, 0.75, 0.32, 0.3, 1.0)
    L.box("plastic_dark", -0.25, -0.18, 1.0, 0.25, 0.25, 1.05)
    L.box("screen", -0.12, -0.3, 0.88, 0.0, -0.29, 0.96)
    L.box("paper", -0.2, -0.33, 0.62, 0.2, -0.05, 0.64)

def kitchen(g, x, y, z, fx, fy, w=4.0):
    """Counter run against a wall; (x, y) = wall-side centre, cooks face the wall (-fx, -fy)."""
    L = Lf(g, x, y, z, fx, fy)
    hw = w/2
    L.box("white", -hw, 0, 0.1, hw - 0.9, 0.6, 0.88)
    L.box("plastic_dark", -hw, 0.05, 0, hw - 0.9, 0.55, 0.1)
    L.box("stone_floor", -hw - 0.02, 0, 0.88, hw - 0.88, 0.64, 0.92)
    for i in range(int((w - 0.9)/0.6)):
        u = -hw + 0.3 + i*0.6
        L.box("alu", u - 0.08, 0.6, 0.78, u + 0.08, 0.63, 0.8)
    L.box("alu", -0.6, 0.12, 0.88, 0.0, 0.5, 0.93)                     # sink
    L.box("alu", -0.32, 0.08, 0.93, -0.28, 0.12, 1.2)
    L.box("plastic_dark", 0.4, 0.1, 0.92, 0.8, 0.45, 1.35)            # coffee machine
    L.box("screen", 0.5, 0.45, 1.15, 0.7, 0.452, 1.28)
    L.box("white", -hw, 0, 1.5, hw - 0.9, 0.35, 2.3)                    # upper cabinets
    for i in range(int((w - 0.9)/0.6)):
        u = -hw + 0.3 + i*0.6
        L.box("frame", u + 0.29, 0.35, 1.5, u + 0.31, 0.355, 2.3)
    L.box("alu", hw - 0.85, 0, 0, hw, 0.7, 2.0)                         # fridge
    L.box("frame", hw - 0.85, 0.7, 1.25, hw, 0.705, 1.27)
    L.box("plastic_dark", hw - 0.12, 0.7, 1.35, hw - 0.08, 0.74, 1.8)

def planter_box(g, z, x0, y0, x1, y1, h=0.75):
    A.box(g, "wood", x0, y0, z, x1, y1, z + h)
    A.box(g, "soil", x0 + 0.06, y0 + 0.06, z + h, x1 - 0.06, y1 - 0.06, z + h + 0.03)
    nx = max(2, int((x1 - x0)/0.32)); ny = max(1, int((y1 - y0)/0.32))
    for i in range(nx):
        for j in range(ny):
            px = x0 + (i + 0.5)*(x1 - x0)/nx + U(-0.06, 0.06); py = y0 + (j + 0.5)*(y1 - y0)/ny + U(-0.06, 0.06)
            r = random.random()
            if r < 0.25:          # upright grass tufts
                for q in range(4):
                    A.prism(g, random.choice(["leaf2", "leaf3"]), px + U(-0.06, 0.06), py + U(-0.06, 0.06),
                            z + h, z + h + U(0.35, 0.6), 0.025, 4, 0.003, False)
            else:
                rr = U(0.13, 0.22)
                A.blob(g, random.choice(["leaf1", "leaf2", "leaf2", "leaf3"]), px, py, z + h + rr*0.6, rr, rr, rr*0.85, 1, 0.22)
    for i in range(3):
        px = U(x0 + 0.4, x1 - 0.4); py = U(y0 + 0.3, y1 - 0.3)
        A.prism(g, "bark", px, py, z + h, z + h + 1.2, 0.03, 6, 0.02)
        for k in range(4):
            a = random.random()*math.tau
            A.blob(g, random.choice(["leaf1", "leaf2"]), px + math.cos(a)*0.2, py + math.sin(a)*0.2,
                   z + h + U(1.1, 1.7), 0.3, 0.3, 0.26, 1, 0.25)

def bench_seat(g, x0, y0, x1, y1, z, h=0.45):
    A.box(g, "wood_light", x0, y0, z + h - 0.05, x1, y1, z + h)
    A.box(g, "plastic_dark", x0 + 0.1, y0 + 0.05, z, x0 + 0.16, y1 - 0.05, z + h - 0.05)
    A.box(g, "plastic_dark", x1 - 0.16, y0 + 0.05, z, x1 - 0.1, y1 - 0.05, z + h - 0.05)

# ------------------------------------------------------------------ rooms
TOPICS = ["專案進度會議", "產品規劃討論", "客戶需求會議", "AI 模型評估會議", "設計審查", "每週站立會議"]

def meeting_room(g, z, r, tv_side="w", seats=None):
    x0, y0, x1, y1 = r
    cx, cy = (x0 + x1)/2, (y0 + y1)/2
    long_x = (x1 - x0) >= (y1 - y0)
    tl = (max(x1 - x0, y1 - y0) - 2.2); tw = 1.1
    if long_x:
        A.box(g, "wood_light", cx - tl/2, cy - tw/2, z + 0.72, cx + tl/2, cy + tw/2, z + 0.76)
        A.box(g, "plastic_dark", cx - tl/2 + 0.4, cy - 0.12, z, cx + tl/2 - 0.4, cy + 0.12, z + 0.72)
    else:
        A.box(g, "wood_light", cx - tw/2, cy - tl/2, z + 0.72, cx + tw/2, cy + tl/2, z + 0.76)
        A.box(g, "plastic_dark", cx - 0.12, cy - tl/2 + 0.4, z, cx + 0.12, cy + tl/2 - 0.4, z + 0.72)
    n = max(2, int(tl/0.8))
    topic = random.choice(TOPICS); busy = random.random() < 0.65
    for i in range(n):
        t = -tl/2 + (i + 0.5)*tl/n
        for side in (-1, 1):
            if long_x: sx, sy, fx, fy = cx + t, cy + side*(tw/2 + 0.35), 0, -side
            else: sx, sy, fx, fy = cx + side*(tw/2 + 0.35), cy + t, -side, 0
            office_chair(g, sx, sy, z, fx, fy, "fabric")
            if busy and random.random() < 0.7:
                person(g, sx + fx*0.03, sy + fy*0.03, z, fx, fy, "talk", topic)
    # screen and whiteboard on the two short walls
    if long_x:
        wall_tv(g, x0 + 0.08, cy, z, 1, 0); whiteboard(g, x1 - 0.08, cy, z, -1, 0, min(2.0, y1 - y0 - 1.0))
        if busy: person(g, x0 + 0.7, cy + tw/2 + 0.2, z, 1, -0.4, "present", "簡報中")
    else:
        wall_tv(g, cx, y1 - 0.08, z, 0, -1); whiteboard(g, cx, y0 + 0.08, z, 0, 1, min(2.0, x1 - x0 - 1.0))
        if busy: person(g, cx - tw/2 - 0.2, y1 - 0.7, z, 0.4, -1, "present", "簡報中")
    plant(g, x1 - 0.45, y1 - 0.45, z, "snake")

def manager_office(g, z, r, door_side="s"):
    x0, y0, x1, y1 = r
    patch(g, z - 0.012, r, "wood_floor")
    cx = (x0 + x1)/2
    # desk faces south (towards the door); bookcase behind on the north wall
    dy = y1 - 1.6
    work_desk(g, cx, dy, z, 0, -1, "wood", 1.8, 0.8, True, "fabric")
    A.box(g, "wood", cx + 0.9, dy - 0.39, z + 0.71, cx + 1.4, dy + 0.9, z + 0.75)      # L return
    A.box(g, "white", cx + 1.0, dy - 0.3, z, cx + 1.35, dy + 0.8, z + 0.71)
    for i, bx in enumerate((cx - 1.0, cx + 0.9)):
        if x0 + 0.5 < bx - 0.9 and bx + 0.9 < x1 - 0.4:
            bookcase(g, bx, y1 - 0.25, z, 0, -1, 1.8, 2.1)
    side_chair(g, cx - 0.4, dy - 1.2, z, 0, 1, "fabric_teal"); side_chair(g, cx + 0.4, dy - 1.2, z, 0, 1, "fabric_teal")
    rug(g, z, cx - 1.4, y0 + 0.6, cx + 1.4, dy - 0.6, "rug")
    armchair(g, x0 + 0.7, y0 + 1.2, z, 1, 0, "fabric_mustard")
    plant(g, x1 - 0.6, y0 + 0.65, z, "tall")
    poster(g, x0 + 0.07, (y0 + y1)/2 + 0.6, z, 1, 0)

def pantry(g, z, r):
    x0, y0, x1, y1 = r
    patch(g, z - 0.012, r, "stone_floor")
    w = min(5.0, x1 - x0 - 0.6)
    kitchen(g, x0 + 0.3 + w/2, y1, z, 0, -1, w)
    # cafe tables
    tw = x1 - x0
    nt = max(1, int((tw - 0.8)/2.4))
    for i in range(nt):
        tx = x0 + (i + 0.5)*tw/nt
        round_table(g, tx, y0 + 1.6, z, 0.45, "white", 3, random.choice(["喝咖啡聊天", "邊吃午餐邊討論", "休息一下"]))
    person(g, x0 + 0.3 + w*0.35, y1 - 1.0, z, 0, 1, "stand", "沖一杯咖啡")
    plant(g, x1 - 0.55, y1 - 0.6, z, "round")

def print_room(g, z, r):
    x0, y0, x1, y1 = r
    printer(g, x0 + 0.8, y1 - 0.5, z, 0, -1)
    for fx_ in (x0 + 1.8, x0 + 2.65):
        if fx_ + 0.45 < x1: filing_cabinet(g, fx_, y1 - 0.4, z, 0, -1)
    if x1 - x0 > 3.6:
        bookcase(g, x1 - 1.0, y1 - 0.22, z, 0, -1, 1.6, 2.0, 0.38, "white", 0.7)
    A.box(g, "white", x0 + 0.2, y0 + 0.3, z + 0.85, x0 + 1.6, y0 + 0.9, z + 0.89)
    A.box(g, "plastic_dark", x0 + 0.25, y0 + 0.35, z, x0 + 1.55, y0 + 0.85, z + 0.85)
    if random.random() < 0.6: person(g, x0 + 0.8, y1 - 1.1, z, 0, 1, "stand", "去影印文件")

def huddle_room(g, z, r):
    x0, y0, x1, y1 = r
    patch(g, z - 0.012, r, "wood_floor")
    cx, cy = (x0 + x1)/2, (y0 + y1)/2
    round_table(g, cx, cy, z, 0.55, "wood_light", 4, random.choice(TOPICS) if random.random() < 0.6 else None)
    wall_tv(g, x1 - 0.08, cy, z, -1, 0, 1.4)
    plant(g, x0 + 0.45, y1 - 0.5, z, "tall")
    bookcase(g, cx, y0 + 0.3, z, 0, 1, min(1.8, x1 - x0 - 1.2), 1.0, 0.36, "white", 0.8)

def lounge_corner(g, z, cx, cy, act="休息聊天"):
    rug(g, z, cx - 1.6, cy - 1.3, cx + 1.6, cy + 1.3, "fabric_green")
    sofa2(g, cx, cy + 0.9, z, 0, -1, 2.2, "fabric_grey")
    armchair(g, cx - 1.1, cy - 0.5, z, 1, 0.3, "fabric_mustard")
    armchair(g, cx + 1.1, cy - 0.5, z, -1, 0.3, "fabric_teal")
    low_table(g, cx, cy, z)
    plant(g, cx + 1.75, cy + 1.0, z, "tall")
    if random.random() < 0.7:
        person(g, cx - 0.4, cy + 0.85, z, 0, -1, "talk", act, 0.42)
        person(g, cx + 1.05, cy - 0.48, z, -1, 0.3, "talk", act, 0.42)

def fill_pods(g, z, r, excl, n=3, top="white"):
    x0, y0, x1, y1 = r
    pw, pd, sx, sy = 1.6*n, 3.9, 1.6*n + 1.5, 4.5
    nx = max(0, int((x1 - x0 - pw)/sx) + 1); ny = max(0, int((y1 - y0 - pd)/sy) + 1)
    ox = x0 + (x1 - x0 - ((nx - 1)*sx + pw))/2 + pw/2
    oy = y0 + (y1 - y0 - ((ny - 1)*sy + pd))/2 + pd/2
    placed = []
    for i in range(nx):
        for j in range(ny):
            cx, cy = ox + i*sx, oy + j*sy
            fp = (cx - pw/2 - 0.1, cy - pd/2, cx + pw/2 + 0.1, cy + pd/2)
            if any(overlaps(fp, e) for e in excl): continue
            desk_pod(g, cx, cy, z, n, top); placed.append((cx, cy))
    return placed, (ox, oy, nx, ny, sx, sy)

# ------------------------------------------------------------------ floor plan
COLS = []   # column-free: the 7.2 m interior column grid was removed (see campus_v2.py)

# Standard-floor planning lines (y), derived for the 21.2 m deep plate with the 10 m core:
#   window desks | 1.8 aisle | desk pods | 1.8 aisle | mid band (lounge / meeting) | 3.0 corridor | rooms
PL = dict(dy=-9.41, aisleS=(-8.22, -6.42), py=-4.82, aisleN=(-3.22, -1.42), my0=-1.42, my1=2.41, ny0=5.5,
          link=3.1, pods=(-9.1, -2.4, 4.3, 11.0))   # wall faces: corridor 3.0 m clear between finished faces

def office_floor(k, lab=False):
    """Column-free partitioned office floor around the central core (stair west, lifts open south)."""
    g = f"F{k}"; zt = zf(k) + 0.03; z = zt + 0.012
    gx0, gy0, gx1, gy1 = G(k)
    slab_with_hole(g, "carpet", (gx0, gy0, gx1, gy1), zf(k), zt, CORE)
    cx0, cy0, cx1, cy1 = CORE
    wx0 = gx0 if k != 2 else -12.4                 # F2: feature stair from the lobby on the west
    wx1, ex0 = cx0, cx1                            # rooms run up to the core shear walls
    ny0, my0, my1 = PL["ny0"], PL["my0"], PL["my1"]
    # F2/F3 (widest east band): the corridor east of the core sits 0.2 m further south so the pantry keeps
    # at least its original area (v1 69.3 m²); the 3.0 m corridor width is unchanged.
    ny0e = ny0 - 0.2 if (gx1 - (cx1 + 1.5)) >= 10.0 else ny0
    my1e = my1 - (ny0 - ny0e)
    band = (wx0, my1, gx1, ny0)                    # 3.0 m public corridor in front of the rooms
    patch(g, zt, (wx0, band[1], cx0, band[3]), "wood_floor")
    patch(g, zt, (cx1, my1e, gx1, ny0e), "wood_floor")
    lay = dict(lab=lab, wx0=wx0, gx=[gx0, gy0, gx1, gy1], ny0w=ny0, ny0e=ny0e, my1w=my1, my1e=my1e, rooms={},
               mr=None, lounge=None, huddle=None)
    patch(g, zt, LOBBY, "stone_floor")
    # --- north-west rooms (manager office takes the dead-end of the corridor → deeper room)
    W = wx1 - wx0
    if W >= 9.5:
        split = wx0 + 4.6
        lay["rooms"]["主管辦公室"] = [wx0, my1, split, gy1]; lay["rooms"]["西北會議室"] = [split, ny0, wx1, gy1]
        manager_office(g, z, (wx0, my1, split, gy1))
        wall(g, zt, wx0, my1, split, my1)
        wall(g, zt, split, my1, split, gy1, doors=[(ny0 - my1 - 1.55, 1.3)], door_m="door_red", swing=-1)
        meeting_room(g, z, (split, ny0, wx1, gy1))
        glass_wall(g, zt, split, ny0, wx1, ny0, doors=[(W - 4.6 - 3.0 - 1.3, 1.3)])
    else:
        lay["rooms"]["西北會議室"] = [wx0, ny0, wx1, gy1]
        meeting_room(g, z, (wx0, ny0, wx1, gy1))
        glass_wall(g, zt, wx0, ny0, wx1, ny0, doors=[(W - 3.0 - 1.3, 1.3)])
        wall(g, zt, wx0, my1, wx0, ny0) if k == 2 else None
    # --- north-east: same use as the original plan (pantry if the old east band was >= 5.5 m)
    E = gx1 - ex0; E_old = gx1 - (cx1 + 1.5)
    if E_old >= 5.5:
        lay["rooms"]["東北茶水間"] = [ex0, ny0e, gx1, gy1]
        pantry(g, z, (ex0, ny0e, gx1, gy1))
        wall(g, zt, ex0, ny0e, gx1, ny0e, doors=[(0.9, 1.3), (E - 2.6, 1.8)], door_m="door_blue", swing=1)
    elif E_old >= 2.4:
        lay["rooms"]["東北影印室"] = [ex0, ny0e, gx1, gy1]
        print_room(g, z, (ex0, ny0e, gx1, gy1))
        wall(g, zt, ex0, ny0e, gx1, ny0e, doors=[(0.6, 1.3)], door_m="door_blue", swing=1)
    # --- middle band: lounge west, glass meeting room east (3.0 m links either side of the lift lobby)
    # glass meeting room in the middle band: east of the lift lobby when it is at least as large as the
    # original room (v1: x 6.1…min(gx1−0.3, 12.5), 3.9 m deep), otherwise mirrored to the west side and the
    # lounge takes the east side (F5).
    mr = None; lounge_x = -10.5 if W >= 5.5 else None
    if not lab and E_old >= 6.0:
        v1_area = (min(gx1 - 0.3, cx1 + 1.5 + 7.0) - (cx1 + 2.1))*3.9
        ex1 = min(gx1, cx1 + PL["link"] + 7.0)
        if gx1 - ex1 < 2.0: ex1 = gx1                                   # no leftover sliver: run to the glass
        mr = (cx1 + PL["link"], my0 + 0.05, ex1, my1e - 0.1)
        if (mr[2] - mr[0])*(mr[3] - mr[1]) < v1_area and W >= 12.0:
            wdt = max(7.0, v1_area/(my1 - 0.1 - my0 - 0.05) + 0.3)
            mr = (cx0 - PL["link"] - wdt, my0 + 0.05, cx0 - PL["link"], my1 - 0.1)
            lounge_x = (cx1 + PL["link"] + gx1)/2 - 0.2
        lay["mr"] = [round(v, 3) for v in mr]; lay["mr_v1_area"] = round(v1_area, 2)
        lay["rooms"]["玻璃會議室"] = lay["mr"]
    if not lab and lounge_x is not None:
        lay["lounge"] = [round(lounge_x, 3), round((my0 + my1)/2 - 0.1, 3)]
        lounge_corner(g, z, lounge_x, (my0 + my1)/2 - 0.1, random.choice(["休息聊天", "腦力激盪", "非正式討論"]))
    if mr:
        meeting_room(g, z, mr)
        glass_wall(g, zt, mr[0], mr[1], mr[2], mr[1])
        west = mr[2] < cx0
        door_off = (mr[2] - mr[0] - 1.42) if west else 0.12             # door end nearest the lift lobby
        glass_wall(g, zt, mr[0], mr[3], mr[2], mr[3], doors=[(door_off, 1.3)])     # door onto the public corridor
        if west or mr[0] > cx1: glass_wall(g, zt, mr[0], mr[1], mr[0], mr[3])
        if mr[2] < gx1 - 0.5: glass_wall(g, zt, mr[2], mr[1], mr[2], mr[3])
    # --- open office in the south band
    excl = [grow(LOBBY, 0.0)]
    if lab: excl.append((gx0, -7.2, gx0 + 9.0, -0.6)); excl.append((-4.0, -7.6, 4.0, -2.9))
    if k == 2: excl.append((-16.5, -1.0, -12.5, 10.0))
    if not lab:
        hr = (gx0, gy0, -13.5, -2.2)                 # south-west huddle room (door opens onto the 1.8 m aisle)
        lay["huddle"] = list(hr); lay["rooms"]["西南小會議室"] = list(hr)
        huddle_room(g, z, hr)
        wall(g, zt, hr[2], hr[1], hr[2], hr[3], doors=[(hr[3] - hr[1] - 1.5, 1.3)], door_m="door_blue", swing=1)
        glass_wall(g, zt, hr[0], hr[3], hr[2], hr[3])
        excl.append(hr)
    py = PL["py"]
    for px in PL["pods"]:
        fp = (px - 2.4, py - 1.6, px + 2.4, py + 1.6)
        if fp[0] < gx0 + 0.3 or fp[2] > gx1 - 0.3 or fp[1] < gy0 + 0.25 or any(overlaps(fp, e) for e in excl[1:]): continue
        desk_pod(g, px, py, z, 3, random.choice(["white", "white", "wood_light"]))
    if gy0 <= -9.5:
        dy = PL["dy"]
        x = gx0 + 1.4
        while x + 0.8 < gx1 - 0.8:
            run = 0
            while run < 3 and x + 0.8 < gx1 - 0.8:
                fp = (x - 0.8, dy - 0.4, x + 0.8, dy + 1.18)
                if any(overlaps(fp, e) for e in excl[1:]): break
                work_desk(g, x, dy, z, 0, -1, "wood_light", 1.5)
                x += 1.6; run += 1
            if run:
                plant(g, x - 0.2, dy, z, random.choice(["snake", "round"]))
            x += 1.4 if run else 0.8
    # aisles with walkers
    acts = ["拿咖啡回座位", "去找同事討論", "前往會議室", "去影印文件"]
    for ay in (sum(PL["aisleS"])/2, sum(PL["aisleN"])/2):
        Lr, xa, xb = free_run(ay, gx0 + 1.2, gx1 - 1.2, excl[1:])
        if Lr > 6: walker(g, [(xa, ay), (xb, ay)], z, random.choice(acts))
    # plants at the dead ends of the mid band / corridor (never inside a required clear path)
    plant(g, gx0 + 0.75, my0 + 0.75, z, "tall", 1.2)
    plant(g, gx1 - 0.38, my1e + 0.45, z, "snake")
    if W >= 9.5: planter_box(g, z, cx0 - 0.55, my1 + 0.1, cx0 - 0.05, my1 + 2.85)
    # wooden slat cladding on the core's south face between the stair door and the first lift
    x = STAIR_DOOR[1] + 0.15
    while x < LIFT_DOORS[0][0] - 0.2:
        A.box(g, "wood", x - 0.045, cy0 - 0.1, zt, x + 0.045, cy0, zt + 3.4)
        x += 0.24
    A.box(g, "wood", STAIR_DOOR[1] + 0.1, cy0 - 0.12, zt, LIFT_DOORS[0][0] - 0.2, cy0, zt + 0.12)
    lay["pods"] = [p for p in PL["pods"] if p - 2.4 >= gx0 + 0.3 and p + 2.4 <= gx1 - 0.3
                   and not any(overlaps((p - 2.4, PL["py"] - 1.6, p + 2.4, PL["py"] + 1.6), e) for e in excl[1:])]
    lay["window_desks"] = gy0 <= -9.5
    if "LAYOUT" in globals(): LAYOUT[g] = lay
