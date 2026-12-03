"""AI Green Tower V3.1 — presentation-style residential plan (A-104) + check sheet helpers + target comparison (A-104-R).

Style follows references/A104_目標配置.png (user, 2026-12-03): fine top-view outlines of every furniture item, floor lines,
room names, door swing arcs and teal entry arrows; no dimensions on the main sheet (those live on A-104-K).
All geometry is read from blueprints/FloorLayouts.json via generate_floor_plans (same SSOT as Blender and the validators).
Imported by generate_floor_plans.py; do not run directly.
"""
import math, os, base64, html

P = dict(ext="#4a4f55", core="#43484e", demise="#4a4f55", partition="#80868d", glass="#9cc3d5", ln="#4b5563", thin="#9aa1a9",
         floor="#cfd4da", tile="#d5dadf", hall="#e4eff1", teal="#0f7c86", text="#3a4048", stair="#7b7f85", fill="#ffffff",
         lift="#eef2f4", mep="#f1efea", stairfill="#f1efea")

def frame(rect, back):
    """Local furniture frame: u runs along the wall the item backs onto, v from that wall into the room."""
    x0, y0, x1, y1 = rect
    Lw, D = (x1 - x0, y1 - y0) if back in ("S", "N") else (y1 - y0, x1 - x0)
    def T(u, v):
        if back == "S": return (x0 + u, y0 + v)
        if back == "N": return (x0 + u, y1 - v)
        if back == "W": return (x0 + v, y0 + u)
        return (x1 - v, y0 + u)
    return T, Lw, D

class Draw:
    def __init__(s, sh): s.sh = sh
    def poly(s, pts, stroke=P["ln"], sw=1.0, fill="none", dash=None, closed=True, op=1):
        s.sh.poly(pts, stroke, sw, fill=fill, dash=dash, closed=closed, op=op)
    def box(s, T, u0, v0, u1, v1, **k): s.poly([T(u0, v0), T(u1, v0), T(u1, v1), T(u0, v1)], **k)
    def ell(s, T, cu, cv, ru, rv, n=28, a0=0.0, a1=2*math.pi, closed=True, **k):
        pts = [T(cu + ru*math.cos(a0 + (a1 - a0)*i/n), cv + rv*math.sin(a0 + (a1 - a0)*i/n)) for i in range(n + (0 if closed else 1))]
        s.poly(pts, closed=closed, **k)
    def line(s, T, a, b, stroke=P["ln"], sw=0.9, dash=None): s.sh.line(T(*a), T(*b), stroke, sw, dash=dash)

    # ---------------------------------------------------------------- furniture symbols (u along back wall, v into room)
    def furniture(s, f):
        t = f["type"]; back = f.get("back", "S")
        if t in ("TERRACE_SPOT", "PLANT_PROXY"): return
        T, L, D = frame(f["rect"], back)
        fn = getattr(s, "f_" + t.lower(), None)
        if fn is None: s.box(T, 0, 0, L, D, fill=P["fill"]); return
        fn(T, L, D)

    def f_bed_double(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"], sw=1.1)
        s.box(T, 0, 0, L, 0.07, fill="#e5e7eb", sw=0.8)                        # headboard
        for u0 in (0.12, L/2 + 0.04):                                            # two pillows
            s.box(T, u0, 0.12, u0 + L/2 - 0.16, 0.52, fill=P["fill"], sw=0.9)
            s.line(T, (u0 + 0.05, 0.32), (u0 + L/2 - 0.21, 0.32), P["thin"], 0.5)
        s.poly([T(0, 0.66), T(L*0.62, 0.66), T(L, 0.5)], closed=False, sw=0.9)    # folded duvet edge
        s.poly([T(L*0.62, 0.66), T(L*0.7, 0.78), T(L, 0.78)], closed=False, sw=0.6, stroke=P["thin"])

    def f_nightstand(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"])
        cu, cv, r = L/2, D/2, min(L, D)*0.32
        s.ell(T, cu, cv, r, r, sw=0.8); s.ell(T, cu, cv, r*0.45, r*0.45, sw=0.6)
        s.line(T, (cu - r, cv), (cu + r, cv), sw=0.5); s.line(T, (cu, cv - r), (cu, cv + r), sw=0.5)

    def _hangers(s, T, L, D, step=0.11):
        s.box(T, 0, 0, L, D, fill=P["fill"])
        s.line(T, (0.04, D/2), (L - 0.04, D/2), P["thin"], 0.6)
        u = 0.08
        while u < L - 0.06:
            s.line(T, (u - 0.03, 0.08), (u + 0.03, D - 0.08), P["ln"], 0.6); u += step
    def f_wardrobe(s, T, L, D): s._hangers(T, L, D, 0.13)
    def f_hanging_closet(s, T, L, D): s._hangers(T, L, D, 0.09)

    def _xbox(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"]); s.box(T, 0.04, 0.04, L - 0.04, D - 0.04, sw=0.5, stroke=P["thin"])
        s.line(T, (0.04, 0.04), (L - 0.04, D - 0.04), P["thin"], 0.6, dash="5,3"); s.line(T, (0.04, D - 0.04), (L - 0.04, 0.04), P["thin"], 0.6, dash="5,3")
    f_storage_cabinet = f_shoe_cabinet = f_tall_cabinet = _xbox

    def f_sofa_main(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"], sw=1.1)
        s.box(T, 0, 0, L, 0.2, fill="#f3f4f6", sw=0.8)                          # back
        s.box(T, 0, 0, 0.16, D, fill="#f3f4f6", sw=0.8); s.box(T, L - 0.16, 0, L, D, fill="#f3f4f6", sw=0.8)
        n = 3; w = (L - 0.32)/n
        for i in range(n):
            u0 = 0.16 + i*w
            s.box(T, u0 + 0.02, 0.22, u0 + w - 0.02, D - 0.04, sw=0.7)
            s.ell(T, u0 + w/2, 0.12, w*0.36, 0.07, sw=0.6, stroke=P["thin"])  # back cushions
    def f_sofa_chaise(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"], sw=1.1); s.box(T, 0.04, 0.04, L - 0.16, D - 0.04, sw=0.7)
        s.box(T, L - 0.16, 0, L, D, fill="#f3f4f6", sw=0.8)

    def f_tv_console(s, T, L, D):
        s._xbox(T, L, D); s.box(T, L*0.18, -0.06, L*0.82, -0.02, fill="#d1d5db", sw=0.6)   # wall-mounted TV edge

    def f_dining_set(s, T, L, D):
        x0, y0, x1, y1 = s._rect
        along_x = (x1 - x0) >= (y1 - y0)
        def W(a, b): return (x0 + a, y0 + b) if along_x else (x0 + b, y0 + a)
        Ln, Dp = (max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0))
        tb = [(0.0, 0.4), (Ln, Dp - 0.4)]
        s.poly([W(0.02, 0.4), W(Ln - 0.02, 0.4), W(Ln - 0.02, Dp - 0.4), W(0.02, Dp - 0.4)], fill=P["fill"], sw=1.1)
        for k in range(3):
            c = Ln*(k + 0.5)/3
            for side in (0, 1):
                base = 0.4 if side == 0 else Dp - 0.4; dirn = -1 if side == 0 else 1
                pts = [W(c + 0.2*math.cos(math.pi*i/14), base + dirn*0.32*math.sin(math.pi*i/14)) for i in range(15)]
                s.poly(pts, closed=False, sw=0.8, stroke=P["ln"])
                s.poly([W(c - 0.17, base + dirn*0.04), W(c + 0.17, base + dirn*0.04)], closed=False, sw=0.5, stroke=P["thin"])

    def f_desk_set(s, T, L, D):
        def chair(u0):
            s.box(T, u0, 0.08, u0 + 0.65, 0.73, fill=P["fill"], sw=0.9)
            s.box(T, u0, 0.08, u0 + 0.65, 0.2, fill="#f3f4f6", sw=0.7)
            s.box(T, u0, 0.2, u0 + 0.1, 0.73, sw=0.6); s.box(T, u0 + 0.55, 0.2, u0 + 0.65, 0.73, sw=0.6)
        chair(0.0); chair(L - 0.65)
        s.box(T, 0.7, 0.0, L - 0.7, D, fill=P["fill"], sw=1.0)

    def f_fridge(s, T, L, D):
        s._xbox(T, L, D)
        c = T(L/2, D/2); s.sh.text((c[0], c[1] - 0.05), "REF.", 8, P["text"], bg=True)
    def f_sink_counter(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"])
        s.box(T, 0.15, 0.12, L - 0.15, D - 0.1, sw=0.9); s.ell(T, L/2, D - 0.2, 0.025, 0.025, sw=0.6)
        s.line(T, (L/2, 0.03), (L/2, 0.13), sw=0.9)
    def f_cooktop_counter(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"]); s.box(T, 0.06, 0.08, L - 0.06, D - 0.08, sw=0.6, stroke=P["thin"])
        for cu in (L*0.28, L*0.72):
            s.ell(T, cu, D/2, 0.13, 0.13, sw=0.8); s.ell(T, cu, D/2, 0.07, 0.07, sw=0.6)
            s.line(T, (cu - 0.13, D/2), (cu + 0.13, D/2), sw=0.5); s.line(T, (cu, D/2 - 0.13), (cu, D/2 + 0.13), sw=0.5)
    def f_toilet(s, T, L, D):
        s.box(T, 0.02, 0.0, L - 0.02, 0.18, fill=P["fill"], sw=0.9)
        s.ell(T, L/2, 0.42, L*0.42, 0.25, fill=P["fill"], sw=0.9); s.ell(T, L/2, 0.43, L*0.28, 0.16, sw=0.6)
    def f_vanity(s, T, L, D):
        s.box(T, 0, 0, L, D, fill=P["fill"]); s.box(T, L*0.22, 0.08, L*0.78, D - 0.07, sw=0.8)
        s.ell(T, L/2, D*0.55, 0.025, 0.025, sw=0.6); s.line(T, (L/2, 0.02), (L/2, 0.1), sw=0.9)
    def f_shower(s, T, L, D):
        s.box(T, 0, 0, L, D, fill="#f7f9fa", sw=0.6, stroke=P["thin"])
        s.ell(T, L, D, L*0.98, D*0.98, a0=math.pi, a1=1.5*math.pi, closed=False, sw=0.9, stroke=P["ln"])
        s.ell(T, 0.2, 0.2, 0.035, 0.035, sw=0.6); s.line(T, (0.05, 0.12), (0.05, 0.28), sw=0.9)

# -------------------------------------------------------------------------------------------- sheet
def floor_lines(sh, rect, horizontal, step, color, sw=0.55):
    x0, y0, x1, y1 = rect
    if horizontal:
        y = y0 + step
        while y < y1 - 1e-6: sh.line((x0, y), (x1, y), color, sw); y += step
    else:
        x = x0 + step
        while x < x1 - 1e-6: sh.line((x, y0), (x, y1), color, sw); x += step

def present_walls(sh, G, L):
    for w in L["walls"]:
        solid, wins, doors, ax, t0, t1 = G.wall_pieces(w)
        col = P.get(w["kind"], P["partition"])
        for r in solid:
            if w["kind"] in ("glass", "rail"): sh.rect(r, fill=P["glass"], stroke=P["glass"], sw=0.6, op=0.8)
            else: sh.rect(r, fill=col, stroke=col, sw=0.3)
        for r, o in wins:
            sh.rect(r, fill="#ffffff", stroke=P["ext"], sw=0.7)
            m = 0.3*((r[3] - r[1]) if ax == "x" else (r[2] - r[0]))
            if ax == "x":
                for yy in (r[1] + m, r[3] - m): sh.line((r[0], yy), (r[2], yy), P["ln"], 0.6)
            else:
                for xx in (r[0] + m, r[2] - m): sh.line((xx, r[1]), (xx, r[3]), P["ln"], 0.6)
        for o in doors: present_door(sh, o, ax, t0, t1)

def present_door(sh, o, ax, t0, t1):
    c, cl = o["center"], o["clear"]; r0, r1 = c - cl/2, c + cl/2
    Pp = (lambda a, t: (a, t)) if ax == "x" else (lambda a, t: (t, a))
    if o["type"] == "lift_door":
        tm = t1 - 0.04; sh.line(Pp(r0, tm), Pp(r1, tm), P["ln"], 2.2); return
    if o["type"] == "opening" or o["swing"] == "none": return
    if o["swing"] == "slide":
        tm = (t0 + t1)/2; n = o.get("leaves", 1); lw = cl/n
        sh.line(Pp(r0, tm - 0.03), Pp(r0 + lw + 0.05, tm - 0.03), P["ln"], 1.4)
        sh.line(Pp(r1 - lw - 0.05, tm + 0.03), Pp(r1, tm + 0.03), P["ln"], 1.4); return
    side = 1 if o["swing"] == "+" else -1; face = t1 if side > 0 else t0
    hinge, other = (r0, r1) if o.get("hinge", "a") == "a" else (r1, r0)
    sh.line(Pp(hinge, face), Pp(hinge, face + side*cl), P["ln"], 1.6)
    pts = [Pp(hinge + (other - hinge)*math.cos(th), face + side*cl*math.sin(th)) for th in [math.pi/2*i/20 for i in range(21)]]
    sh.poly(pts, P["ln"], 0.8, dash="5,3")

def present_core(sh, G, t):
    CORE, S = G.CORE, G.STAIRS.get(t)
    st = CORE["stair"]; x0, y0, x1, y1 = st["box_interior"]
    sh.rect([x0, y0, x1, y1], fill=P["stairfill"])
    if S:
        for seg in S["segments"]:
            if "landing" in seg: continue
            l0, l1 = seg["lane"]; d = 1 if seg["y_to"] > seg["y_from"] else -1
            for k in range(seg["treads"] + 1):
                y = seg["y_from"] + k*S["tread_m"]*d; sh.line((l0, y), (l1, y), P["stair"], 0.9)
            xm = (l0 + l1)/2 + (0.35 if d > 0 else -0.35)
            sh.line((xm, seg["y_from"]), (xm, seg["y_to"]), P["stair"], 0.7)
            sh.poly([(xm - 0.1, seg["y_to"] - 0.2*d), (xm, seg["y_to"]), (xm + 0.1, seg["y_to"] - 0.2*d)], P["stair"], 0.7)
    sh.text(((x0 + x1)/2, 5.9), "樓梯間", 15, P["text"])
    sh.text(((x0 + x1)/2, 0.35), "樓梯平台", 12, P["text"])
    for i, k in enumerate("AB"):
        e = CORE["elevators"][k]; sx0, sy0, sx1, sy1 = e["shaft"]
        sh.rect(e["shaft"], fill=P["lift"]); cx0, cy0, cx1, cy1 = e["car_interior"]
        sh.rect(e["car_interior"], fill=P["lift"], stroke=P["ln"], sw=1.0)
        for a, b in (((sx0, sy0), (cx0, cy0)), ((sx1, sy0), (cx1, cy0)), ((sx0, sy1), (cx0, cy1)), ((sx1, sy1), (cx1, cy1))):
            sh.line(a, b, P["ln"], 0.7)
        sh.text(((sx0 + sx1)/2, 5.0), f"電梯 {i + 1}", 13, P["text"])
    m = CORE["mep"]; sh.rect([m[0], 3.75, m[2], m[3]], fill=P["mep"]); sh.text(((m[0] + m[2])/2, 5.2), "設備管道間", 11, P["text"])

def present_sheet(G):
    """A-104 main sheet (target style). G = generate_floor_plans module (Sheet, LAY, CORE, wall_pieces, …)."""
    L = G.LAY["RES"]; fl = G.FIRST["RES"]
    tr = [r for T in L.get("terraces", []) for r in T.get("rects", [T["rect"]])]   # balconies may project outside the body
    bounds = (min([-9.3] + [r[0] - 0.3 for r in tr]), min([-7.5] + [r[1] - 0.4 for r in tr]),
              max([9.5] + [r[2] + 0.4 for r in tr]), max([7.2] + [r[3] + 0.3 for r in tr]))
    sh = PresentSheet("A-104", "雙戶住宅樓層 平面圖", bounds, scale=62, panel=300,
                      sub=f"{fl['label']}  ·  A／B 戶型替換配置（依目標配置圖）")
    dr = Draw(sh)
    o = G.BB["body"]["outer"]; sh.rect(o, fill="#ffffff")
    for r in L["rooms"]:
        if r["id"] == "HALL":
            for rc in r["rects"]: sh.rect(rc, fill=P["hall"])
        if r["use"] in ("residence", "terrace"):
            horiz = r["id"].endswith(("BED", "CLOSET"))
            for rc in r["rects"]:
                if r["use"] == "terrace" or r["id"].endswith("BATH"):
                    floor_lines(sh, rc, True, 0.3, P["tile"]); floor_lines(sh, rc, False, 0.3, P["tile"])
                else: floor_lines(sh, rc, horiz, 0.32, P["floor"])
    for T in L.get("terraces", []):
        for r in T.get("rects", [T["rect"]]): sh.rect(r, stroke=P["ln"], sw=0.8)
        for r in T.get("rails", []): sh.rect(r, fill=P["glass"], stroke=P["ln"], sw=0.5)
    present_core(sh, G, "RES")
    for f in L["furniture"]:
        dr._rect = f["rect"]; dr.furniture(f)
    present_walls(sh, G, L)
    hall = next(r for r in L["rooms"] if r["id"] == "HALL")["rects"][0]
    sh.text(((hall[0] + hall[2])/2 + 0.3, 2.7), "公共走廊／電梯廳", 16, P["text"])
    for lb in L.get("labels", []):
        sh.text((lb["x"], lb["y"]), lb["text"], lb.get("size", 12.5), P["text"], rot=lb.get("rot", 0), bg=lb.get("bg", False))
    for a in L.get("entry_arrows", []):
        pts = a["pts"]; sh.poly(pts, P["teal"], 2.4)
        (xa, ya), (xb, yb) = pts[-2], pts[-1]; ang = math.atan2(yb - ya, xb - xa); hl = 0.22
        sh.poly([(xb - hl*math.cos(ang - 0.45), yb - hl*math.sin(ang - 0.45)), (xb, yb), (xb - hl*math.cos(ang + 0.45), yb - hl*math.sin(ang + 0.45))],
                P["teal"], 2.4, fill=P["teal"], closed=True)
        lx, ly = a.get("label_at", pts[0]); sh.text((lx, ly), a["label"], 13, P["teal"], bg=True)
    sh.panel = [("配置說明", None, 19, "#1f2937"), ("", None, 8, None),
                ("A 戶｜左下", None, 16, P["teal"]), ("入口朝上接公共廳", None, 12.5, "#4b5563"), ("陽台朝下（內凹＋外伸）", None, 12.5, "#4b5563"),
                ("", None, 10, None),
                ("B 戶｜右側", None, 16, P["teal"]), ("入口朝左接公共廳", None, 12.5, "#4b5563"), ("陽台朝右（內凹＋外伸）", None, 12.5, "#4b5563"),
                ("", None, 10, None),
                ("藍線｜入戶動線", None, 16, P["teal"]), ("", None, 10, None),
                ("兩戶同類家具共用", None, 12.5, "#4b5563"), ("同一套公尺尺寸", None, 12.5, "#4b5563"), ("（見 A-104-K）", None, 12.5, "#4b5563")]
    sh.foot = "配置依 references/A104_目標配置.png｜尺寸、面積與通道淨距見 A-104-K 校核圖（由 blueprints 座標計算）"
    return sh

class PresentSheet:
    """Minimal sheet with the same world→px transform as generate_floor_plans.Sheet but the target's page layout."""
    def __init__(s, num, title, bounds, scale=62, panel=300, sub=""):
        s.num, s.title, s.sub = num, title, sub
        s.x0, s.y0, s.x1, s.y1 = bounds; s.S = scale; s.padx = 70; s.top = 120
        s.pw = (s.x1 - s.x0)*scale; s.ph = (s.y1 - s.y0)*scale
        s.W = int(s.pw + 2*s.padx + panel); s.H = int(s.ph + s.top + 90)
        s.el = []; s.panel = []; s.foot = ""
    def X(s, x): return round(s.padx + (x - s.x0)*s.S, 2)
    def Y(s, y): return round(s.top + (s.y1 - y)*s.S, 2)
    def rect(s, r, fill="none", stroke="none", sw=1, op=1, dash=None):
        x0, y0, x1, y1 = r; d = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<rect x="{s.X(x0)}" y="{s.Y(y1)}" width="{round((x1 - x0)*s.S, 2)}" height="{round((y1 - y0)*s.S, 2)}" fill="{fill}" '
                    f'fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
    def line(s, a, b, stroke="#000", sw=1, dash=None, op=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<line x1="{s.X(a[0])}" y1="{s.Y(a[1])}" x2="{s.X(b[0])}" y2="{s.Y(b[1])}" stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{op}"{d}/>')
    def poly(s, pts, stroke="#000", sw=1, fill="none", dash=None, op=1, closed=False):
        p = " ".join(f"{s.X(x)},{s.Y(y)}" for x, y in pts); tag = "polygon" if closed else "polyline"
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<{tag} points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{op}" stroke-linejoin="round"{d}/>')
    def text(s, p, t, size=12, fill="#111", anchor="middle", weight="normal", rot=0, bg=False):
        x, y = s.X(p[0]), s.Y(p[1]); tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
        if bg:
            w = len(str(t))*size*0.95 + 8
            s.el.append(f'<rect x="{x - w/2}" y="{y - size*0.9}" width="{w}" height="{size*1.3}" fill="#fff" fill-opacity="0.9"{tr}/>')
        s.el.append(f'<text x="{x}" y="{y}" font-family="Microsoft JhengHei, Noto Sans TC, sans-serif" font-size="{size}" fill="{fill}" '
                    f'text-anchor="{anchor}" font-weight="{weight}"{tr}>{html.escape(str(t))}</text>')
    def svg(s):
        F = "Microsoft JhengHei, Noto Sans TC, sans-serif"; px = int(s.pw + 2*s.padx) - 10
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.W}" height="{s.H}" viewBox="0 0 {s.W} {s.H}">',
               f'<rect width="{s.W}" height="{s.H}" fill="#ffffff"/>',
               f'<text x="{s.padx}" y="62" font-family="{F}" font-size="38" fill="#2b2f35">{html.escape(s.num)}  {html.escape(s.title)}</text>',
               f'<text x="{s.padx}" y="96" font-family="{F}" font-size="17" fill="#6b7280">{html.escape(s.sub)}</text>',
               f'<line x1="{s.padx}" y1="110" x2="{s.W - 40}" y2="110" stroke="#c9ced3" stroke-width="1.2"/>']
        out += s.el
        out.append(f'<line x1="{px}" y1="{s.top + 10}" x2="{px}" y2="{s.H - 110}" stroke="#c9ced3" stroke-width="1.2"/>')
        y = s.top + 50
        for t, _, size, col in s.panel:
            if t: out.append(f'<text x="{px + 28}" y="{y}" font-family="{F}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
            y += size + 12
        fy = s.H - 50
        out.append(f'<line x1="{s.padx}" y1="{fy - 30}" x2="{s.W - 40}" y2="{fy - 30}" stroke="#c9ced3" stroke-width="1.2"/>')
        out.append(f'<text x="{s.padx}" y="{fy}" font-family="{F}" font-size="15" fill="#4b5563">{html.escape(s.foot)}</text>')
        return "\n".join(out + ["</svg>"])

def compare_svg(target_png, new_png, out_svg, title_left="目標配置（references/A104_目標配置.png）", title_right="新版 A-104（由 blueprints 產生）"):
    """Side-by-side comparison, both in the same orientation (stair left, front façade down)."""
    import struct
    def size(p):
        b = open(p, "rb").read(24); return struct.unpack(">II", b[16:24])
    imgs = []
    for p in (target_png, new_png):
        w, h = size(p); imgs.append((base64.b64encode(open(p, "rb").read()).decode(), w, h))
    H = 900; pad = 30; top = 90
    ws = [round(w*H/h) for _, w, h in imgs]
    W = pad*3 + sum(ws)
    F = "Microsoft JhengHei, Noto Sans TC, sans-serif"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H + top + 50}" viewBox="0 0 {W} {H + top + 50}">',
           f'<rect width="100%" height="100%" fill="#fff"/>',
           f'<text x="{pad}" y="42" font-family="{F}" font-size="26" fill="#222">A-104-R　目標配置與新版主圖對照（同方向：樓梯在左、正面朝下）</text>']
    x = pad
    for (b64, w, h), ww, tt in zip(imgs, ws, (title_left, title_right)):
        out.append(f'<text x="{x}" y="{top - 14}" font-family="{F}" font-size="17" fill="#0f7c86">{html.escape(tt)}</text>')
        out.append(f'<image href="data:image/png;base64,{b64}" x="{x}" y="{top}" width="{ww}" height="{H}"/>')
        out.append(f'<rect x="{x}" y="{top}" width="{ww}" height="{H}" fill="none" stroke="#ccc"/>')
        x += ww + pad
    out.append("</svg>")
    with open(out_svg, "w", encoding="utf-8") as fh: fh.write("\n".join(out))
    return out_svg, (W, H + top + 50)
