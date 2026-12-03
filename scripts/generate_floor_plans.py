"""AI Green Tower V3.1 — formal drawing set (SVG master → PNG via headless Edge/Chrome).

Every line comes from blueprints/*.json (the same SSOT the Blender graybox is built from); measured clear widths,
paths and test status come from validation/*.json produced on the actual Blender geometry. No hand-drawn or AI images.

    python scripts/generate_floor_plans.py            # SVG + PNG into drawings/
"""
import json, math, os, subprocess, html, base64, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BPD = os.path.join(ROOT, "blueprints"); VAL = os.path.join(ROOT, "validation"); OUT = os.path.join(ROOT, "drawings")
def J(p):
    with open(p, encoding="utf-8") as fh: return json.load(fh)
BB = J(os.path.join(BPD, "BuildingBlueprint.json")); CORE = J(os.path.join(BPD, "VerticalCoreBlueprint.json"))
LAY = J(os.path.join(BPD, "FloorLayouts.json"))["layouts"]; STAIRS = J(os.path.join(BPD, "StaircaseSpec.json"))["per_floor_type"]
STACK = BB["graybox_stack"]; FT = BB["floor_types"]
def VJ(n):
    p = os.path.join(VAL, n); return J(p) if os.path.exists(p) else None
GEO, CLR, NAVR = VJ("geometry_results.json"), VJ("clearance_results.json"), VJ("navigation_results.json")
FIRST = {}
for f in STACK: FIRST.setdefault(f["type"], f)
SHEET_FLOOR = {"LOBBY": ("A-101", "一樓 接待中心 平面圖"), "REC": ("A-102", "二樓 娛樂中心 平面圖"), "OFFICE": ("A-103", "標準小型辦公樓層 平面圖"),
               "RES": ("A-104", "雙戶住宅樓層 平面圖"), "ROOF": ("A-106", "屋頂空中花園 平面圖")}
FONT = "Microsoft JhengHei, Noto Sans TC, sans-serif"
C = dict(ext="#3b3f45", core="#55595f", demise="#55595f", partition="#8a8f96", glass="#6fb3d2", feature="#9aa0a6", rail="#6fb3d2",
         furn="#4f7fc4", plant="#4f9a57", human="#e8891c", door="#a0703c", dim="#c2410c", ok="#15803d", bad="#dc2626", room="#1f2937",
         stair="#7c6f64", lift="#5b6b7f", sweep="#f59e0b", path="#c0267a", nav="#9ad29d")

def esc(s): return html.escape(str(s))

class Sheet:
    def __init__(s, num, title, bounds, scale=46, panel=330, sub=""):
        s.num, s.title, s.sub = num, title, sub
        s.x0, s.y0, s.x1, s.y1 = bounds; s.S = scale; s.pad = 60
        s.W = int((s.x1 - s.x0)*scale + 2*s.pad + panel); s.H = int((s.y1 - s.y0)*scale + 2*s.pad + 70)
        s.H = max(s.H, 760); s.panel_x = int((s.x1 - s.x0)*scale + 2*s.pad)
        s.el = []; s.legend = []; s.notes = []
    def X(s, x): return round(s.pad + (x - s.x0)*s.S, 2)
    def Y(s, y): return round(s.pad + 40 + (s.y1 - y)*s.S, 2)
    def rect(s, r, fill="none", stroke="none", sw=1, op=1, dash=None, rx=0, extra=""):
        x0, y0, x1, y1 = r
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<rect x="{s.X(x0)}" y="{s.Y(y1)}" width="{round((x1 - x0)*s.S, 2)}" height="{round((y1 - y0)*s.S, 2)}" fill="{fill}" '
                    f'fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d} rx="{rx}" {extra}/>')
    def line(s, a, b, stroke="#000", sw=1, dash=None, op=1, cap="butt"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<line x1="{s.X(a[0])}" y1="{s.Y(a[1])}" x2="{s.X(b[0])}" y2="{s.Y(b[1])}" stroke="{stroke}" stroke-width="{sw}" '
                    f'stroke-opacity="{op}" stroke-linecap="{cap}"{d}/>')
    def poly(s, pts, stroke="#000", sw=1, fill="none", dash=None, op=1, closed=False):
        p = " ".join(f"{s.X(x)},{s.Y(y)}" for x, y in pts); tag = "polygon" if closed else "polyline"
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<{tag} points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-opacity="{op}" stroke-linejoin="round"{d}/>')
    def circle(s, c, r, fill="none", stroke="none", sw=1, op=1):
        s.el.append(f'<circle cx="{s.X(c[0])}" cy="{s.Y(c[1])}" r="{round(r*s.S, 2)}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"/>')
    def path(s, d, stroke="#000", sw=1, fill="none", op=1):
        s.el.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" fill-opacity="{op}"/>')
    def text(s, p, t, size=11, fill="#111", anchor="middle", weight="normal", rot=0, bg=False):
        x, y = s.X(p[0]), s.Y(p[1])
        tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
        if bg:
            w = len(str(t))*size*0.62 + 6
            s.el.append(f'<rect x="{x - w/2 if anchor == "middle" else x - 3}" y="{y - size*0.85}" width="{w}" height="{size*1.2}" fill="#fff" fill-opacity="0.82"{tr}/>')
        s.el.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}"{tr}>{esc(t)}</text>')
    def dim(s, a, b, label, off=0.0, horizontal=True, color=C["dim"], size=11):
        """Dimension line between world points a and b, offset (m) perpendicular."""
        if horizontal:
            y = a[1] + off; s.line((a[0], y), (b[0], y), color, 1)
            for x in (a[0], b[0]): s.line((x, y - 0.12), (x, y + 0.12), color, 1); s.line((x, a[1]), (x, y), color, 0.5, dash="2,2")
            s.text(((a[0] + b[0])/2, y + 0.12), label, size, color, bg=True)
        else:
            x = a[0] + off; s.line((x, a[1]), (x, b[1]), color, 1)
            for y in (a[1], b[1]): s.line((x - 0.12, y), (x + 0.12, y), color, 1); s.line((a[0], y), (x, y), color, 0.5, dash="2,2")
            s.text((x - 0.12, (a[1] + b[1])/2), label, size, color, rot=-90, bg=True)
    def image(s, href, bounds):
        x0, y0, x1, y1 = bounds
        s.el.append(f'<image href="{href}" x="{s.X(x0)}" y="{s.Y(y1)}" width="{round((x1 - x0)*s.S, 2)}" height="{round((y1 - y0)*s.S, 2)}" preserveAspectRatio="none" opacity="0.92"/>')
    def svg(s):
        px = s.panel_x
        # grow the sheet when the side-panel notes need more height than the plan
        nl = sum(len(wrap(n, max(24, int((s.W - px - 40)/12.5)))) for n in s.notes)
        s.H = max(s.H, int(96 + 10 + 22*len(s.legend) + 30 + 17*nl + 6*len(s.notes) + 110))
        head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.W}" height="{s.H}" viewBox="0 0 {s.W} {s.H}">',
                f'<rect width="{s.W}" height="{s.H}" fill="#ffffff"/>',
                f'<text x="{s.pad}" y="38" font-family="{FONT}" font-size="22" font-weight="bold" fill="#111">{esc(s.num)}　{esc(s.title)}</text>',
                f'<text x="{s.pad}" y="60" font-family="{FONT}" font-size="12" fill="#555">{esc(s.sub)}</text>']
        tail = [f'<line x1="{px}" y1="20" x2="{px}" y2="{s.H - 20}" stroke="#ccc"/>']
        y = 96
        tail.append(f'<text x="{px + 18}" y="{y}" font-family="{FONT}" font-size="14" font-weight="bold">圖例</text>'); y += 10
        for (kind, color, label) in s.legend:
            y += 22
            if kind == "rect": tail.append(f'<rect x="{px + 18}" y="{y - 11}" width="22" height="12" fill="{color}" stroke="#333" stroke-width="0.5"/>')
            elif kind == "line": tail.append(f'<line x1="{px + 18}" y1="{y - 5}" x2="{px + 40}" y2="{y - 5}" stroke="{color}" stroke-width="3"/>')
            elif kind == "dash": tail.append(f'<line x1="{px + 18}" y1="{y - 5}" x2="{px + 40}" y2="{y - 5}" stroke="{color}" stroke-width="2" stroke-dasharray="4,3"/>')
            elif kind == "dot": tail.append(f'<circle cx="{px + 29}" cy="{y - 5}" r="6" fill="{color}"/>')
            tail.append(f'<text x="{px + 50}" y="{y}" font-family="{FONT}" font-size="12">{esc(label)}</text>')
        y += 30
        for n in s.notes:
            for ln in wrap(n, max(24, int((s.W - px - 40)/12.5))):
                tail.append(f'<text x="{px + 18}" y="{y}" font-family="{FONT}" font-size="11.5" fill="#333">{esc(ln)}</text>'); y += 17
            y += 6
        # scale bar + title block
        sb_y = s.H - 70
        tail.append(f'<rect x="{px + 18}" y="{sb_y}" width="{5*s.S}" height="6" fill="none" stroke="#111"/>')
        for k in range(5):
            if k % 2 == 0: tail.append(f'<rect x="{px + 18 + k*s.S}" y="{sb_y}" width="{s.S}" height="6" fill="#111"/>')
        tail.append(f'<text x="{px + 18}" y="{sb_y + 22}" font-family="{FONT}" font-size="11">0　　1　　2　　3　　4　　5 m（比例尺：{s.S} px = 1 m）</text>')
        tail.append(f'<text x="{px + 18}" y="{s.H - 24}" font-family="{FONT}" font-size="10.5" fill="#666">AI Green Tower V3.1 · {esc(BB["version"])} · 由 blueprints/*.json 生成</text>')
        return "\n".join(head + s.el + tail + ["</svg>"])

def wrap(t, n):
    out, cur = [], ""
    for ch in t:
        cur += ch
        if len(cur) >= n and ch in "，。；、）) " or len(cur) >= n + 6: out.append(cur); cur = ""
    if cur: out.append(cur)
    return out

# ------------------------------------------------------------------ plan primitives
def wall_pieces(w):
    """Solid plan pieces of a wall (cut plane 1.2 m) + window spans + door openings."""
    x0, y0, x1, y1 = w["rect"]; ax = w["axis"]
    a0, a1 = (x0, x1) if ax == "x" else (y0, y1); t0, t1 = (y0, y1) if ax == "x" else (x0, x1)
    def R(a, b): return [a, t0, b, t1] if ax == "x" else [t0, a, t1, b]
    solid, wins, doors = [], [], []
    cur = a0
    for o in sorted(w["openings"], key=lambda o: o["rough"][0]):
        r0, r1 = max(o["rough"][0], a0), min(o["rough"][1], a1)
        if r0 > cur: solid.append(R(cur, r0))
        if o["type"] == "window":
            if o.get("sill", 0) < 1.2 < o.get("head", 2.9): wins.append((R(r0, r1), o))
            else: solid.append(R(r0, r1))
        else:
            solid += [R(r0, r0 + 0.05), R(r1 - 0.05, r1)]; doors.append(o)
        cur = max(cur, r1)
    if cur < a1: solid.append(R(cur, a1))
    return solid, wins, doors, ax, t0, t1

def draw_door(sh, w, o, ax, t0, t1, sweep_fill=False):
    c, cl = o["center"], o["clear"]; r0, r1 = c - cl/2, c + cl/2
    P = (lambda a, t: (a, t)) if ax == "x" else (lambda a, t: (t, a))
    if o["type"] == "lift_door":
        tm = t1 - 0.04
        sh.line(P(r0, tm), P(c, tm), C["lift"], 3); sh.line(P(c, tm), P(r1, tm), C["lift"], 3); return
    if o["swing"] in ("slide", "none"):
        tm = (t0 + t1)/2
        if o["swing"] == "slide":
            n = o.get("leaves", 1); lw = cl/n
            sh.line(P(r0, tm - 0.04), P(r0 + lw, tm - 0.04), C["door"], 2.2)
            if n > 1: sh.line(P(r1 - lw, tm + 0.04), P(r1, tm + 0.04), C["door"], 2.2)
            else: sh.line(P(r1 - lw*0.15, tm + 0.04), P(r1, tm + 0.04), C["door"], 1)
        return
    side = 1 if o["swing"] == "+" else -1; face = t1 if side > 0 else t0
    hinge, other = (r0, r1) if o.get("hinge", "a") == "a" else (r1, r0)
    tip = P(hinge, face + side*cl)
    sh.line(P(hinge, face), tip, C["door"], 2.4)
    pts = [P(hinge + (other - hinge)*math.cos(th), face + side*cl*math.sin(th)) for th in [math.pi/2*i/16 for i in range(17)]]
    if sweep_fill:
        sh.poly([P(hinge, face)] + pts, C["sweep"], 1, fill=C["sweep"], op=0.9, closed=True)
        sh.el[-1] = sh.el[-1].replace('fill="#f59e0b"', 'fill="#f59e0b" fill-opacity="0.25"')
    sh.poly(pts, C["door"], 0.9, dash="3,2")

def draw_walls(sh, L, sweep_fill=False, door_labels=False):
    for w in L["walls"]:
        solid, wins, doors, ax, t0, t1 = wall_pieces(w)
        col = C.get(w["kind"], "#666")
        for r in solid:
            if w["kind"] in ("glass", "rail"): sh.rect(r, fill=col, stroke=col, sw=0.6, op=0.55)
            else: sh.rect(r, fill=col, stroke=col, sw=0.3)
        for r, o in wins:
            sh.rect(r, fill="#ffffff", stroke=C["ext"], sw=0.8)
            if ax == "x": sh.line((r[0], (r[1] + r[3])/2), (r[2], (r[1] + r[3])/2), C["glass"], 1.6)
            else: sh.line(((r[0] + r[2])/2, r[1]), ((r[0] + r[2])/2, r[3]), C["glass"], 1.6)
        for o in doors:
            draw_door(sh, w, o, ax, t0, t1, sweep_fill)
            if door_labels:
                p = (o["center"], (t0 + t1)/2) if ax == "x" else ((t0 + t1)/2, o["center"])
                sh.text((p[0], p[1] - 0.32 if ax == "x" else p[1]), f"{o['clear']:.2f}", 8.5, C["door"], bg=True)

def draw_core(sh, t, labels=True):
    st = CORE["stair"]; S = STAIRS.get(t)
    x0, y0, x1, y1 = st["box_interior"]
    sh.rect([x0, y0, x1, y1], fill="#f3efe9")
    if S:
        for seg in S["segments"]:
            if "landing" in seg: continue
            l0, l1 = seg["lane"]; d = 1 if seg["y_to"] > seg["y_from"] else -1
            for k in range(seg["treads"] + 1):
                y = seg["y_from"] + k*S["tread_m"]*d; sh.line((l0, y), (l1, y), C["stair"], 0.7)
            if seg["flight"] <= 2:
                xm = (l0 + l1)/2; sh.line((xm, seg["y_from"]), (xm, seg["y_to"]), C["stair"], 1.1)
                tip = seg["y_to"]; sh.poly([(xm - 0.15, tip - 0.25*d), (xm, tip), (xm + 0.15, tip - 0.25*d)], C["stair"], 1.1)
                if labels: sh.text((xm, (seg["y_from"] + seg["y_to"])/2), f"上 {seg['risers']} 級", 9, C["stair"], rot=-90, bg=True)
        wm = sum(st["well"])/2; f1 = next(s for s in S["segments"] if "flight" in s)
        sh.line((wm, f1["y_from"]), (wm, f1["y_to"]), C["glass"], 2.2)
    else:
        sh.text(((x0 + x1)/2, 3.0), "樓梯由下層抵達", 10, C["stair"], bg=True)
    sh.rect(st["front_landing"], fill="none", stroke=C["stair"], sw=0.6, dash="4,3")
    if labels: sh.text(((x0 + x1)/2, 0.35), "樓梯平台 1.80 m", 9.5, C["stair"], bg=True)
    for k in "AB":
        e = CORE["elevators"][k]; sx0, sy0, sx1, sy1 = e["shaft"]
        sh.rect(e["shaft"], fill="#eef1f5"); sh.line((sx0, sy0), (sx1, sy1), C["lift"], 0.6); sh.line((sx0, sy1), (sx1, sy0), C["lift"], 0.6)
        sh.rect(e["car_interior"], fill="none", stroke=C["lift"], sw=1.2)
        if labels:
            cx = (sx0 + sx1)/2
            sh.text((cx, 5.35), f"電梯{k}", 12, C["lift"], weight="bold", bg=True); sh.text((cx, 4.85), "車廂 2.0×2.2 m · 6 人", 9, C["lift"], bg=True)
    m = CORE["mep"]; sh.rect([m[0], 3.75, m[2], m[3]], fill="#ece7f3")
    if labels: sh.text(((m[0] + m[2])/2, 5.2), "設備", 9.5, "#6b5b8a"); sh.text(((m[0] + m[2])/2, 4.8), "管道間", 9.5, "#6b5b8a")

def room_label(sh, r, area=True, dims=True, size=12):
    rc = max(r["rects"], key=lambda q: (q[2] - q[0])*(q[3] - q[1]))
    cx, cy = (rc[0] + rc[2])/2, (rc[1] + rc[3])/2
    if r["use"] == "core": return
    sh.text((cx, cy + 0.18), r["name"], size, C["room"], weight="bold", bg=True)
    t = []
    if area: t.append(f"{r['area_m2']:.1f} m²（{r['area_ping']:.1f} 坪）")
    if dims and len(r["rects"]) == 1: t.append(f"{rc[2] - rc[0]:.2f} × {rc[3] - rc[1]:.2f} m")
    if t: sh.text((cx, cy - 0.22), " · ".join(t), size - 2.5, "#374151", bg=True)

def draw_furniture(sh, L, labels=True, collide_only=False):
    for f in L["furniture"]:
        if collide_only and not f["collide"]: continue
        x0, y0, x1, y1 = f["rect"]
        if f["type"] == "PLANT_PROXY":
            sh.circle(((x0 + x1)/2, (y0 + y1)/2), (x1 - x0)/2, fill=C["plant"], op=0.35, stroke=C["plant"], sw=1); continue
        if f["type"] == "PAVILION_POSTS":
            sh.rect(f["rect"], stroke="#7c6f64", sw=1, dash="6,4"); continue
        sh.rect(f["rect"], fill=C["furn"], op=0.16, stroke=C["furn"], sw=1, dash="4,2")
        if labels and (x1 - x0) * (y1 - y0) > 0.5:
            sh.text(((x0 + x1)/2, (y0 + y1)/2 - 0.05), f["label"].split("（")[0][:9], 8, "#1e3a8a")

def draw_terraces(sh, L, labels=True):
    for T in L.get("terraces", []):
        sh.rect(T["rect"], fill="#eef7ee", stroke=C["rail"], sw=2)
        x0, y0, x1, y1 = T["rect"]
        if labels and (x1 - x0) < (y1 - y0):        # narrow side terrace → vertical labels
            sh.text(((x0 + x1)/2 - 0.2, (y0 + y1)/2), T["name"], 11, "#166534", weight="bold", rot=-90, bg=True)
            sh.text(((x0 + x1)/2 + 0.35, (y0 + y1)/2), f"{(x1 - x0):.2f}×{(y1 - y0):.2f} m = {(x1 - x0)*(y1 - y0):.1f} m²（{(x1 - x0)*(y1 - y0)/3.305785:.1f} 坪）", 9, "#166534", rot=-90, bg=True)
        elif labels:
            sh.text(((x0 + x1)/2, (y0 + y1)/2 + 0.15), T["name"], 11, "#166534", weight="bold", bg=True)
            sh.text(((x0 + x1)/2, (y0 + y1)/2 - 0.25), f"{(x1 - x0):.2f} × {(y1 - y0):.2f} m = {(x1 - x0)*(y1 - y0):.1f} m²（{(x1 - x0)*(y1 - y0)/3.305785:.1f} 坪）· 護欄 {T['rail_h']} m", 9, "#166534", bg=True)
    if L.get("canopy"): sh.rect(L["canopy"], stroke="#888", sw=1, dash="8,4"); x0, y0, x1, y1 = L["canopy"]; sh.text(((x0 + x1)/2, (y0 + y1)/2), "入口雨遮（4.2 m 高）", 9, "#555")

def floor_slab(sh, t):
    o = BB["body"]["outer"]; sh.rect(o, fill="#fafafa", stroke="none")

def checks_for(label):
    return [c for c in (CLR or {}).get("checks", []) if c["floor"] == label]

def draw_checks(sh, label, only_kinds=None, size=8.5):
    for c in checks_for(label):
        if only_kinds and c["kind"] not in only_kinds: continue
        if not c.get("extent"): continue
        ax = "x" if c["id"].split(".")[-1] and c in [] else None
        a, b = c["extent"]; x, y = c["at"]
        L = next(k for k in LAY[next(f["type"] for f in STACK if f["label"] == label)]["checks"] if k["id"] == c["id"].split(".", 1)[1])
        col = C["ok"] if c["status"] == "PASS" else C["bad"]
        if L["axis"] == "x": p0, p1, tp = (a, y), (b, y), ((a + b)/2, y + 0.12)
        else: p0, p1, tp = (x, a), (x, b), (x + 0.12, (a + b)/2)
        sh.line(p0, p1, col, 1.6); sh.circle(p0, 0.05, fill=col); sh.circle(p1, 0.05, fill=col)
        sh.text(tp, f"{c['measured']:.2f}≥{c['required']:.1f}", size, col, rot=(-90 if L["axis"] == "y" else 0), bg=True)

def bounds_for(t):
    if t == "RES": return (-9.6, -9.9, 11.9, 7.6)
    if t in ("REC", "OFFICE"): return (-9.6, -9.9, 9.6, 7.6)
    if t == "LOBBY": return (-9.6, -9.6, 9.6, 7.6)
    return (-9.6, -7.6, 9.6, 7.6)

def overall_dims(sh, t):
    o = BB["body"]["outer"]
    sh.dim((o[0], o[3]), (o[2], o[3]), "18.00 m（外牆外緣）", off=0.45)
    sh.dim((o[0], o[1]), (o[0], o[3]), "14.00 m", off=-0.45, horizontal=False)
    st = CORE["stair"]["box_interior"]
    sh.dim((st[0], 7.0), (st[2], 7.0), "樓梯間 3.40", off=0.95, size=9.5)
    sh.dim((-3.2, 7.0), (3.2, 7.0), "電梯核心 6.40", off=0.95, size=9.5)

def plan_sheet(t, kind="plan"):
    L = LAY[t]; fl = FIRST[t]; num, title = SHEET_FLOOR[t]
    b = bounds_for(t)
    names = {"plan": ("", title, "正式平面圖：外框尺寸、房間名稱／尺寸／面積、牆厚、門洞與開啟方向、窗、電梯、樓梯、家具預留、通道淨寬、露台"),
             "circ": ("-C", title.replace("平面圖", "人員動線分析圖"), "必要路徑（人物半徑 0.35 m）於 Blender 實際幾何上以 BFS 求得；家具與人物占位皆已放入"),
             "furn": ("-F", title.replace("平面圖", "家具占位圖"), "家具占位（真實尺寸）＋互動 Anchor＋家具操作淨空區"),
             "door": ("-D", title.replace("平面圖", "門扇開啟範圍圖"), "每扇平開門的 90° 開啟範圍（橘色）；檢查不得碰到家具或牆"),
             "clear": ("-W", title.replace("平面圖", "通行淨空圖"), "Blender 實際幾何柵格（5 cm）量測之最小淨寬；綠＝通過，紅＝不通過"),
             "coll": ("-X", title.replace("平面圖", "碰撞分析圖"), "碰撞體（牆、玻璃、家具、植栽、人物占位）與人物半徑 0.35 m 的不可通行緩衝"),
             "nav": ("-N", title.replace("平面圖", "Navigation Debug 圖"), "Blender 幾何柵格：深綠 r=0.40 / 中綠 r=0.35 / 淺綠 r=0.28 可行走；藍＝家具；橘＝人物；紫＝路徑")}
    suf, ttl, sub = names[kind]
    panel = 330
    if t == "RES" and kind == "plan":       # A-104 main sheet is the presentation plan; the dimensioned plan becomes the check sheet
        suf, ttl, panel = "-K", "雙戶住宅樓層 尺寸面積淨距校核圖", 600
        sub = "尺寸、坪數、通道淨距的校核圖（主圖 A-104 不標尺寸）；全部數值由 blueprints 座標與 Blender 實測計算"
    sh = Sheet(num + suf, ttl, b, panel=panel, sub=f"{fl['label']}（{fl['stable_id']}）· 樓高 {FT[t]['h']} m · 天花淨高 {FT[t]['ceiling_z'] or '—'} m · {sub}")
    floor_slab(sh, t); draw_terraces(sh, L, labels=(kind == "plan"))
    if kind == "nav":
        png = os.path.join(ROOT, "renders", "phase2", "nav", f"{fl['label']}_nav_debug.png")
        if os.path.exists(png):
            with open(png, "rb") as fh: data = base64.b64encode(fh.read()).decode()
            sh.image("data:image/png;base64," + data, (-9.6, -9.8, 11.8, 7.4))
    draw_core(sh, t, labels=(kind in ("plan", "circ")))
    if kind in ("plan", "furn", "door", "circ", "clear"):
        for r in L["rooms"]:
            if kind == "plan": room_label(sh, r)
            elif kind in ("circ", "clear", "furn", "door"): room_label(sh, r, area=False, dims=False, size=10)
    if kind in ("plan", "furn", "circ", "clear", "door"): draw_furniture(sh, L, labels=(kind in ("plan", "furn")))
    if kind == "coll": draw_furniture(sh, L, labels=False, collide_only=True)
    draw_walls(sh, L, sweep_fill=(kind == "door"), door_labels=(kind in ("plan", "door")))
    if kind == "plan":
        overall_dims(sh, t); draw_checks(sh, fl["label"], only_kinds=("public_corridor", "res_corridor", "lobby_main", "secondary", "res_main",
                                                                        "roof_path", "terrace", "kitchen", "elevator_lobby"))
        sh.legend = [("rect", C["ext"], "外牆 250 mm"), ("rect", C["core"], "核心牆／分戶牆 200 mm"), ("rect", C["partition"], "隔間牆 120 mm"),
                     ("rect", C["glass"], "玻璃隔間／欄杆"), ("line", C["glass"], "窗（剖切高 1.2 m）"), ("line", C["door"], "門扇（90° 開啟）"),
                     ("dash", C["furn"], "家具預留（真實尺寸）"), ("dot", C["plant"], "植栽占位"), ("line", C["ok"], "通道淨寬（實測≥需求）")]
        sh.notes = [f"牆厚：外牆 {BB['walls_m']['exterior']} m、核心牆 {BB['walls_m']['core']} m、分戶牆 {BB['walls_m']['demising']} m、隔間 {BB['walls_m']['partition']} m；樓板 {BB['walls_m']['slab']} m。",
                    "門旁數字＝門淨寬（m）。通道淨寬線上數字＝Blender 實際幾何量測值≥需求值。",
                    "樓梯、電梯、設備管道間位置於所有樓層完全相同（見 A-007）。"]
        if t == "RES":
            ar = (GEO or {}).get("area_detail", {})
            for u in ("A", "B"):
                if u in ar: sh.notes.append(f"{u}戶室內淨面積 {ar[u]['exact_m2']} m²（{ar[u]['exact_ping']} 坪），陽台 {ar[u]['terrace_m2']} m²（{ar[u]['terrace_ping']} 坪，規格約 6 坪 → {'PASS' if ar[u]['terrace_m2'] >= 19.6 else 'FAIL'}）。")
            sh.notes += res_check_notes(L)
    elif kind == "circ":
        nv = next((f for f in (NAVR or {}).get("floors", []) if f["floor"] == fl["label"]), None)
        n_ok = 0
        if nv:
            for nm, pts in nv["polylines"].items(): sh.poly(pts, C["path"], 1.6, op=0.65)
            n_ok = sum(p["status"] == "PASS" for p in nv["paths"])
            for p in nv["paths"][:26]:
                sh.notes.append(f"{'✓' if p['status'] == 'PASS' else '✗'} {p['name']}　通道淨寬 {p['route_clear_width_m']:.2f} m")
            if len(nv["paths"]) > 26: sh.notes.append(f"…其餘 {len(nv['paths']) - 26} 條（見 validation/navigation_results.json）")
        for h in L.get("humans", []): sh.circle(h["pos"], h["radius"], fill=C["human"], op=0.85)
        sh.sub += f"　｜　必要路徑 {n_ok}/{len(nv['paths']) if nv else 0} 通過（r = 0.28 / 0.35 / 0.40 m）"
        sh.legend = [("line", C["path"], "必要路徑（r = 0.35 m 最短路）"), ("dot", C["human"], "人物占位（r 0.28、高 1.75）"), ("dash", C["furn"], "家具占位")]
        sh.notes = sh.notes[:30]
    elif kind == "furn":
        for f in L["furniture"]:
            for z in f["clearance"]:
                if z["need"] > 0: sh.rect(z["rect"], fill="#38bdf8", op=0.18, stroke="#0284c7", sw=0.8, dash="3,2")
            for a in f["anchors"]:
                x, y = a["pos"]; th = math.radians(a["rot"])
                sh.circle((x, y), 0.09, fill="#7c3aed"); sh.line((x, y), (x + 0.3*math.cos(th), y + 0.3*math.sin(th)), "#7c3aed", 1.4)
        fr = [r for r in (CLR or {}).get("furniture", []) if r["floor"] == fl["label"]]
        sh.legend = [("dash", C["furn"], "家具占位（真實尺寸）"), ("rect", "#bae6fd", "家具操作淨空區（椅後 1.2、床側 0.8、床尾 1.0…）"),
                     ("dot", "#7c3aed", "互動 Anchor（箭頭＝朝向）"), ("dot", C["plant"], "植栽占位")]
        sh.notes = [f"家具淨空區檢查：{sum(r['status'] == 'PASS' for r in fr)}/{len(fr)} 通過（淨空區內不得有牆或家具）。",
                    f"本層家具占位 {len(L['furniture'])} 件、互動 Anchor {sum(len(f['anchors']) for f in L['furniture'])} 個。"]
    elif kind == "door":
        dr = [r for r in (CLR or {}).get("doors", []) if r["floor"] == fl["label"]]
        sh.legend = [("rect", "#fde68a", "平開門 90° 開啟範圍"), ("line", C["door"], "門扇"), ("dash", C["furn"], "家具占位")]
        sh.notes = [f"門扇開啟範圍檢查：{sum(r['status'] == 'PASS' for r in dr)}/{len(dr)} 扇不碰家具、牆體。", "滑門、電梯門、無門洞口不需開啟範圍。",
                    "門旁數字＝門淨寬（m）。"]
    elif kind == "clear":
        draw_checks(sh, fl["label"], size=9)
        cs = checks_for(fl["label"])
        sh.legend = [("line", C["ok"], "實測淨寬 ≥ 需求（PASS）"), ("line", C["bad"], "實測淨寬 < 需求（FAIL）")]
        sh.notes = [f"淨寬檢查 {sum(c['status'] == 'PASS' for c in cs)}/{len(cs)} 通過。"] + \
                   [f"{'✓' if c['status'] == 'PASS' else '✗'} {c['name']}：{c['measured']:.2f} m（需 {c['required']:.2f}）" for c in cs][:28]
    elif kind == "coll":
        for h in L.get("humans", []): sh.circle(h["pos"], h["radius"], fill=C["human"], op=0.9)
        for f in L["furniture"]:
            if f["collide"]:
                x0, y0, x1, y1 = f["rect"]; sh.rect([x0 - 0.35, y0 - 0.35, x1 + 0.35, y1 + 0.35], stroke=C["bad"], sw=0.7, dash="2,3", rx=0.35*sh.S)
        sh.legend = [("rect", C["ext"], "牆體碰撞體"), ("dash", C["furn"], "家具碰撞體"), ("dot", C["human"], "人物占位碰撞體"),
                     ("dash", C["bad"], "人物 r=0.35 m 中心不可進入範圍")]
        sh.notes = ["Render／Collision／Navigation 分離：Blender COLLISION 集合每層一個簡化碰撞網格（方盒聯集），NAV_WALKABLE 由實際幾何柵格產生。",
                    "門扇設為可通行（開啟狀態）；電梯門關閉時為碰撞體。"]
    elif kind == "nav":
        nv = next((f for f in (NAVR or {}).get("floors", []) if f["floor"] == fl["label"]), None)
        if nv:
            sh.notes = [f"可行走面積（r=0.35，建築內）：{nv['walkable_m2_r035']} m²",
                        f"必要路徑 {sum(p['status'] == 'PASS' for p in nv['paths'])}/{len(nv['paths'])} 通過；互動 Anchor 可達 {sum(a['status'] == 'PASS' for a in nv['anchors'])}/{len(nv['anchors'])}。",
                        "核心連通：" + "、".join(f"{k}{'✓' if v else '✗'}" for k, v in nv["core_connected"].items())]
            for n in nv["negative"]: sh.notes.append(f"{n['name']}（封閉公共走廊後）：{'不連通 ✓' if n['status'] == 'PASS' else '連通 ✗'}")
        sh.legend = [("rect", "#73b87a", "r = 0.40 m 可行走"), ("rect", "#9ed6a2", "r = 0.35 m"), ("rect", "#cdeccf", "r = 0.28 m"),
                     ("rect", "#5484cc", "家具"), ("rect", "#f28c26", "人物"), ("rect", "#33373f", "牆／無樓板")]
    return sh

# ------------------------------------------------------------------ building-level sheets
def elevation(front=True):
    o = BB["body"]["outer"]; top = STACK[-1]["z"] + FT["ROOF"]["h"] + 1.65
    W0, W1 = (o[0] - 1, o[2] + 3.5) if front else (o[1] - 3.5, o[3] + 1)
    sh = Sheet("A-001" if front else "A-002", "整棟建築 正立面圖" if front else "整棟建築 側立面圖（右側）", (W0, -2.5, W1, top + 1.5), scale=19,
               sub=f"Graybox 疊層 {BB['graybox_scenario']}（{len(STACK) - 1} 層＋RF）· 由 FloorLayouts 外牆開口生成")
    # vertical axis = z (use y slot)
    sh.line((W0, 0), (W1, 0), "#333", 1.5)
    for i, f in enumerate(STACK):
        z = f["z"]; t = f["type"]; L = LAY[t]
        if t == "ROOF":
            a0, a1 = (o[0], o[2]) if front else (o[1], o[3])
            sh.rect([a0, z - 0.32, a1, z], fill="#9ca3af")
            sh.rect([a0, z, a1, z + 1.2], fill="#cfe8f3", stroke=C["rail"], sw=0.8, op=0.6)
            ph = (-9.0, 3.3) if front else (-0.69, 7.0)
            sh.rect([ph[0], z, ph[1], z + FT["ROOF"]["h"]], fill="#d1d5db", stroke="#555", sw=0.8)
            lc = (-3.2, 3.2) if front else (3.55, 7.0)
            sh.rect([lc[0], z + FT["ROOF"]["h"], lc[1], z + FT["ROOF"]["h"] + 1.65], fill="#c4c9d0", stroke="#555", sw=0.8)
            sh.text(((ph[0] + ph[1])/2, z + 1.8), "屋頂梯廳", 9); continue
        h = f["h"]; wid = "EXT.FRONT" if front else "EXT.RIGHT"
        w = next(w for w in L["walls"] if w["id"] == wid)
        a0, a1 = (o[0], o[2]) if front else (o[1], o[3])
        sh.rect([a0, z, a1, z + h - 0.32], fill="#e5e7eb", stroke="#6b7280", sw=0.8)
        sh.rect([a0, z - 0.32, a1, z], fill="#9ca3af")
        for op in w["openings"]:
            r0, r1 = op["rough"]
            if not front: r0, r1 = r0, r1
            if op["type"] == "window": sh.rect([r0, z + op["sill"], r1, z + op["head"]], fill="#bfe1f0", stroke="#4b8bb0", sw=0.8)
            else: sh.rect([r0, z, r1, z + op.get("head", 2.25)], fill="#a0703c", op=0.55, stroke="#5b3a1a", sw=0.8)
        for T in L.get("terraces", []):
            x0, y0, x1, y1 = T["rect"]
            if front and y1 <= o[1] + 1e-6: sh.rect([x0, z - 0.32, x1, z], fill="#9ca3af"); sh.rect([x0, z, x1, z + 1.1], fill="#cfe8f3", stroke=C["rail"], sw=0.8, op=0.5)
            if not front and x0 >= o[2] - 1e-6: sh.rect([y0, z - 0.32, y1, z], fill="#9ca3af"); sh.rect([y0, z, y1, z + 1.1], fill="#cfe8f3", stroke=C["rail"], sw=0.8, op=0.5)
            if not front and y1 <= o[1] + 1e-6: sh.rect([o[1] - 2.4, z - 0.32, o[1], z], fill="#9ca3af"); sh.rect([o[1] - 2.4, z, o[1], z + 1.1], fill="#cfe8f3", stroke=C["rail"], sw=0.8, op=0.5)
        if L.get("canopy") and front: c = L["canopy"]; sh.rect([c[0], 4.2, c[2], 4.4], fill="#6b7280")
        xl = W1 - 0.3
        sh.text((xl, z + h/2), f"{f['label']} {FT[t]['name']}", 10, "#111", anchor="end")
        sh.text((xl, z + h/2 - 0.9), f"FL+{z:.2f} · 樓高 {h} m", 8.5, "#555", anchor="end")
    sh.dim((o[0] if front else o[1], -1.0), (o[2] if front else o[3], -1.0), "18.00 m" if front else "14.00 m", off=-0.6)
    sh.dim((W0 + 0.4, 0), (W0 + 0.4, STACK[-1]["z"]), f"{STACK[-1]['z']:.2f} m（1F 地坪至 RF）", horizontal=False, size=10)
    sh.legend = [("rect", "#e5e7eb", "外牆（實牆）"), ("rect", "#bfe1f0", "窗"), ("rect", "#c8a37f", "門／落地門"), ("rect", "#cfe8f3", "玻璃護欄")]
    sh.notes = ["立面窗、門位置直接讀取 FloorLayouts.json 外牆開口；與 Blender Graybox 同源。", "四面外牆為實牆＋開窗（非全玻璃殼）。"]
    return sh

def section():
    top = STACK[-1]["z"] + FT["ROOF"]["h"] + 1.65
    sh = Sheet("A-003", "整棟建築 垂直剖面圖（剖切於左側樓梯西梯段 x = −7.95 m，向西看）", (-8.2, -2.5, 7.8, top + 1.5), scale=19,
               sub="Y 軸水平（左＝前 −Y、右＝後 +Y），Z 軸垂直。樓梯梯段、平台、樓板開口、電梯井（投影虛線）、底坑與機房頂皆依 SSOT 繪製")
    o = BB["body"]["outer"]; st = CORE["stair"]
    for i, f in enumerate(STACK):
        z = f["z"]; t = f["type"]
        holes = [] if f["level_no"] == 1 else [(st["front_landing"][3], st["box_interior"][3])]
        segs = [(o[1], o[3])]
        for h0, h1 in holes: segs = [(a, h0) for a, b in segs if a < h0] + [(h1, b) for a, b in segs if b > h1]
        for a, b in segs: sh.rect([a, z - 0.32, b, z], fill="#6b7280")
        if t != "ROOF" and FT[t]["ceiling_z"]: sh.line((o[1] + 0.25, z + FT[t]["ceiling_z"]), (st["box_interior"][1] - 0.2, z + FT[t]["ceiling_z"]), "#9ca3af", 1, dash="5,3")
        sh.text((o[1] - 0.6, z + 0.3), f"{f['label']}", 11, "#111", anchor="end", weight="bold")
        sh.text((o[1] - 0.6, z - 0.4), f"+{z:.2f}", 9, "#555", anchor="end")
        if t != "ROOF":
            S = STAIRS[t]
            for seg in S["segments"]:
                if "landing" in seg:
                    r = seg["rect"]; sh.rect([r[1], z + seg["z"] - 0.2, r[3], z + seg["z"]], fill=C["stair"]); continue
                west = seg["lane"][0] < -7.0
                pts = []
                d = 1 if seg["y_to"] > seg["y_from"] else -1
                for k in range(seg["risers"]):
                    y = seg["y_from"] + k*S["tread_m"]*d; zz = z + seg["z_from"] + (k + 1)*S["riser_m"]
                    pts += [(y, zz - S["riser_m"]), (y, zz)] if k == 0 else [(pts[-1][0], zz), (y, zz)] if False else [(y, zz - S["riser_m"]), (y, zz)]
                    pts.append((y + S["tread_m"]*d if k < seg["risers"] - 1 else y, zz))
                sh.poly(pts, C["stair"] if west else "#a8a29e", 1.6 if west else 1.0, dash=None if west else "3,2")
            sh.text((3.0, z + f["h"]/2), f"{S['risers']} 級 × {S['riser_m']*100:.1f} cm · {S['flights']} 跑", 9, C["stair"], bg=True)
            sh.text((3.0, z + f["h"]/2 - 0.8), f"樓高 {f['h']} m · 天花淨高 {FT[t]['ceiling_z']} m", 8.5, "#555", bg=True)
    # lift shafts (projection), pit, overrun
    zt = STACK[-1]["z"] + FT["ROOF"]["h"]
    sh.rect([3.75, -1.5, 6.75, zt + 1.4], stroke=C["lift"], sw=1.2, dash="6,4")
    sh.text((5.25, -0.8), "電梯底坑 1.5 m", 9, C["lift"], bg=True); sh.text((5.25, zt + 0.7), "機房／緩衝頂 1.4 m", 9, C["lift"], bg=True)
    sh.text((5.25, zt/2), "電梯A／B 井道（投影）", 10, C["lift"], rot=-90, bg=True)
    sh.rect([-0.69, zt - 0.32, 7.0, zt], fill="#6b7280"); sh.rect([o[1], -0.32, o[3], 0], fill="#6b7280")
    sh.rect([st["box_interior"][1] - 0.2, 0, st["box_interior"][1], zt - 0.32], fill="#55595f")
    sh.rect([o[3] - 0.25, -1.5, o[3], zt], fill="#3b3f45")
    sh.line((o[1] - 0.2, 0), (o[3] + 0.4, 0), "#111", 1)
    sh.legend = [("line", C["stair"], "西梯段（剖切）"), ("dash", "#a8a29e", "東梯段（投影）"), ("rect", "#6b7280", "樓板 320 mm"), ("dash", C["lift"], "電梯井（投影）"),
                 ("dash", "#9ca3af", "天花板")]
    hd = [r for r in (GEO or {}).get("stairs", []) if "HEAD" in r["id"]]
    sh.notes = ["1F 樓高 6.0 m：同一樓梯間內雙 U 四跑（每跑 9 級），中途平台 +3.00 m；不把住宅層樓梯直接拉長。",
                "梯井以 1.0 m 玻璃欄杆分隔（非全高牆），1F 雙 U 平台上方淨高不受上層影響。"] + \
               [f"{r['name']}：{r['measured']} m（≥2.2）" for r in hd]
    return sh

def core_plan():
    sh = Sheet("A-004", "固定垂直交通核心 平面圖（所有樓層相同）", (-9.4, -1.6, 3.8, 7.6), scale=62,
               sub="左側樓梯（雙跑 U 型、淨寬 1.5 m）＋ 中央雙電梯（井道 2.8×3.0、車廂 2.0×2.2、門 1.2 m）＋ 設備管道間；資料來源 VerticalCoreBlueprint.json")
    L = LAY["RES"]
    sh.rect([-9.0, -1.0, 3.3, 7.0], fill="#fafafa")
    draw_core(sh, "RES")
    for w in L["walls"]:
        if w["id"].startswith("CORE.") or w["id"] in ("EXT.LEFT", "EXT.BACK"):
            ww = dict(w); solid, wins, doors, ax, t0, t1 = wall_pieces(ww)
            for r in solid:
                r = [max(r[0], -9.0), max(r[1], -1.0), min(r[2], 3.3), min(r[3], 7.0)]
                if r[2] > r[0] and r[3] > r[1]: sh.rect(r, fill=C["core"] if w["kind"] == "core" else C["ext"])
            for o in doors: draw_door(sh, w, o, ax, t0, t1, True)
    for k in "AB":
        e = CORE["elevators"][k]
        sh.rect(e["queue"], fill="#fde68a", op=0.5, stroke="#d97706", dash="3,2"); sh.rect(e["exit_zone"], fill="#bbf7d0", op=0.6, stroke="#16a34a", dash="3,2")
        q = e["queue"]; sh.text(((q[0] + q[2])/2, (q[1] + q[3])/2), "排隊", 9, "#92400e", rot=-90)
        x = e["exit_zone"]; sh.text(((x[0] + x[2])/2, (x[1] + x[3])/2), "出口淨空", 9, "#166534")
    st = CORE["stair"]["box_interior"]
    sh.dim((st[0], st[3]), (st[2], st[3]), "3.40", off=0.3); sh.dim((st[0], st[1]), (st[0], st[3]), "7.24", off=-0.3, horizontal=False)
    for ln in CORE["stair"]["lanes"].values(): sh.dim((ln[0], -0.6), (ln[1], -0.6), "1.60（扶手間 1.50）", off=-0.3, size=9)
    for k in "AB":
        sx = CORE["elevators"][k]["shaft"]; sh.dim((sx[0], sx[3]), (sx[2], sx[3]), "2.80", off=0.3, size=10)
        cx = CORE["elevators"][k]["car_interior"]; sh.dim((cx[0], cx[1]), (cx[2], cx[1]), "車廂 2.00", off=0.12, size=9)
        d = CORE["elevators"][k]["door"]; sh.dim((d["center"] - 0.6, 3.55), (d["center"] + 0.6, 3.55), "門 1.20", off=-0.25, size=9)
    sh.dim((3.2, 3.75), (3.2, 6.75), "3.00", off=0.35, horizontal=False, size=10)
    sh.dim((-3.2, 0.55), (-3.2, 3.55), "等候深 3.00", off=-0.35, horizontal=False, size=10)
    sh.legend = [("rect", C["core"], "核心剪力牆 200 mm"), ("rect", "#fde68a", "電梯排隊區（側邊）"), ("rect", "#bbf7d0", "電梯出口淨空區"),
                 ("rect", "#fde68a", "樓梯門 90° 開啟範圍")]
    sh.notes = ["樓梯門 1.2 m 開向公共走廊（逃生方向）。", "排隊區位於電梯門兩側，不擋出口；出口區不得放家具。",
                f"兩部電梯中心線 x = {CORE['centerline_check']['lifts_center_x']} m（建築中軸）。"]
    return sh

def stair_detail():
    types = ["LOBBY", "REC", "OFFICE", "RES"]
    sh = Sheet("A-005", "左側樓梯間 詳細圖（各樓高的梯段配置）", (-9.4, -1.2, -9.4 + 4*4.3, 7.6), scale=44,
               sub="同一樓梯間（3.40 × 7.24 m）依樓高調整級數與跑數；級高 16–18 cm、級深 28 cm、淨寬 1.5 m、平台 1.8 m")
    for i, t in enumerate(types):
        dx = i*4.3; S = STAIRS[t]; st = CORE["stair"]
        def T(p): return (p[0] + dx, p[1])
        x0, y0, x1, y1 = st["box_interior"]
        sh.rect([x0 + dx, y0, x1 + dx, y1], fill="#f3efe9", stroke="#55595f", sw=2)
        for seg in S["segments"]:
            if "landing" in seg:
                r = seg["rect"]; sh.rect([r[0] + dx, r[1], r[2] + dx, r[3]], fill="#e7e0d6", stroke=C["stair"], sw=0.6)
                sh.text(((r[0] + r[2])/2 + dx, (r[1] + r[3])/2), f"平台 +{seg['z']:.2f}", 8.5, C["stair"], bg=True); continue
            l0, l1 = seg["lane"]; d = 1 if seg["y_to"] > seg["y_from"] else -1
            for k in range(seg["treads"] + 1):
                y = seg["y_from"] + k*S["tread_m"]*d; sh.line((l0 + dx, y), (l1 + dx, y), C["stair"], 0.7)
            xm = (l0 + l1)/2 + dx + (0.25 if seg["flight"] > 2 else -0.25 if S["flights"] > 2 else 0)
            sh.line((xm, seg["y_from"]), (xm, seg["y_to"]), C["stair"] if seg["flight"] <= 2 else "#b45309", 1.2,
                    dash=None if seg["flight"] <= 2 else "4,2")
            sh.poly([(xm - 0.13, seg["y_to"] - 0.22*d), (xm, seg["y_to"]), (xm + 0.13, seg["y_to"] - 0.22*d)], C["stair"], 1.2)
            sh.text((xm, (seg["y_from"] + seg["y_to"])/2), f"第{seg['flight']}跑 {seg['risers']}級", 8, C["stair"], rot=-90, bg=True)
        sh.rect([st["front_landing"][0] + dx, st["front_landing"][1], st["front_landing"][2] + dx, st["front_landing"][3]], stroke=C["stair"], sw=0.8, dash="4,3")
        sh.text(((x0 + x1)/2 + dx, -0.85), f"{FT[t]['name']}（樓高 {S['h']} m）", 11, "#111", weight="bold")
        sh.text(((x0 + x1)/2 + dx, 7.25), f"{S['risers']} 級 × {S['riser_m']*100:.2f} cm · {S['flights']} 跑 · 梯段長 {S['run_m']} m", 9, "#333")
    sh.notes = ["1F（6.0 m）採雙 U 四跑：第1、2 跑至中途平台 +3.00 m，第3、4 跑（虛線）疊在其上方，抵達 2F 樓板。",
                "樓梯間尺寸由最嚴苛的 2F（4.8 m、兩跑各 14 級）決定：前平台 1.8 + 梯段 3.64 + 後平台 1.8 = 7.24 m。",
                "所有梯段淨寬（扶手間）1.50 m，頭部淨高經 Blender 射線檢查 ≥ 2.2 m。"]
    return sh

def lift_detail():
    sh = Sheet("A-006", "中央雙電梯 詳細圖（平面＋井道剖面）", (-3.8, -2.6, 13.8, 7.4), scale=46,
               sub="井道 2.8 × 3.0 m、車廂 2.0 × 2.2 m、門淨寬 1.2 m（雙扇中分）、載客 6 人、底坑 1.5 m、頂部緩衝 1.4 m；每層呼叫鈕與樓層顯示")
    draw_core(sh, "RES")
    for w in LAY["RES"]["walls"]:
        if w["id"].startswith("CORE.LIFT"):
            solid, wins, doors, ax, t0, t1 = wall_pieces(w)
            for r in solid: sh.rect(r, fill=C["core"])
            for o in doors: draw_door(sh, w, o, ax, t0, t1)
    for k in "AB":
        e = CORE["elevators"][k]; c = e["door"]["center"]; side = -1 if k == "A" else 1
        sh.rect([c + side*0.95 - 0.06, 3.51, c + side*0.95 + 0.06, 3.55], fill="#111"); sh.text((c + side*0.95, 3.25), "呼叫鈕", 8.5)
        sh.rect(e["queue"], fill="#fde68a", op=0.5); sh.rect(e["exit_zone"], fill="#bbf7d0", op=0.6)
    sh.rect([-3.2, 0.55, 3.2, 3.55], stroke="#16a34a", sw=1, dash="5,3"); sh.text((0, 0.8), "電梯等候區 6.40 × 3.00 m", 10, "#166534", bg=True)
    # section of the shaft (right half of the sheet): z scaled 1:4 into the plan space
    zt = STACK[-1]["z"] + FT["ROOF"]["h"]; k = 8.0/(zt + 3.0)
    def Z(z): return -1.8 + (z + 1.5)*k
    X0 = 6.5; sh.rect([X0, Z(-1.5), X0 + 3.0, Z(zt + 1.4)], stroke=C["lift"], sw=1.5)
    for f in STACK:
        sh.line((X0 - 0.3, Z(f["z"])), (X0 + 3.3, Z(f["z"])), "#6b7280", 1)
        sh.rect([X0 - 0.06, Z(f["z"]), X0, Z(f["z"] + 2.3)], fill=C["lift"])
        sh.text((X0 + 3.5, Z(f["z"]) + 0.05), f"{f['label']} +{f['z']:.2f}（停靠）", 8.5, "#111", anchor="start")
    sh.rect([X0 + 0.4, Z(0), X0 + 2.6, Z(2.55)], fill="#cbd5e1", stroke=C["lift"])
    sh.text((X0 + 1.5, Z(-0.9)), "底坑 1.5 m", 8.5, C["lift"]); sh.text((X0 + 1.5, Z(zt + 0.6)), "緩衝頂 1.4 m", 8.5, C["lift"])
    sh.text((X0 + 1.5, Z(zt + 2.2)), "井道剖面（垂直比例縮小）", 10, "#111", weight="bold")
    sh.notes = [f"兩部電梯服務 1F～RF 共 {len(STACK)} 個停靠層；井道自底坑至屋頂連續、無樓板侵入（Blender 幾何檢查）。",
                "電梯門朝 −Y（前方公共走廊），等候區淨深 3.0 m；住宅入口不正對電梯門。", "Runtime 調度（狀態機、排隊、避讓）屬 Phase 6。"]
    return sh

def overlay():
    sh = Sheet("A-007", "各樓層交通核心 疊合比對圖", (-9.4, -1.6, 3.8, 7.6), scale=62,
               sub="各樓層核心牆、樓梯間、電梯井、門洞、樓板開口疊合（取自 Blender 實際幾何驗證結果）——位置完全一致")
    cols = ["#ef4444", "#f59e0b", "#10b981", "#3b82f6", "#8b5cf6", "#ec4899", "#111827"]
    for i, f in enumerate(STACK):
        L = LAY[f["type"]]; c = cols[i % len(cols)]
        for w in L["walls"]:
            if not w["id"].startswith("CORE."): continue
            solid, wins, doors, ax, t0, t1 = wall_pieces(w)
            for r in solid: sh.rect(r, stroke=c, sw=1.4 if i == 0 else 1.0, op=1, dash=None if i % 2 == 0 else "5,3")
        for k, r in CORE["slab_openings"].items():
            if f["level_no"] == 1 and k in ("stair", "mep_riser"): continue
            sh.rect(r, stroke=c, sw=0.6, dash="2,3")
    sh.legend = [("line", cols[i % len(cols)], f"{f['label']} {FT[f['type']]['name']}") for i, f in enumerate(STACK)]
    al = [r for r in (GEO or {}).get("core", [])]
    sh.notes = [f"核心構件水平位置一致性：{sum(r['status'] == 'PASS' for r in al)}/{len(al)} 通過（每件核心牆在 {len(STACK)} 層只有 1 種平面位置）。",
                "樓板開口：樓梯（前平台除外）、電梯A、電梯B、設備管道；1F 地坪只開電梯底坑。", "新增樓層時只改變 Z 標高與樓梯級數，不改變核心水平位置。"]
    return sh

def unit_detail():
    L = LAY["RES"]
    sh = Sheet("A-105", "單戶 20 坪住宅 詳細平面圖（A 戶，B 戶見 A-104）", (-9.4, -9.8, 3.6, 0.4), scale=60,
               sub="依 references/A104_目標配置.png：主臥左下、更衣間＋衛浴在其上方；客廳右上、餐區右下、廚具沿右牆；內凹陽台朝下")
    sh.rect([-9.0, -7.0, 3.3, -0.4], fill="#fafafa")
    draw_terraces(sh, {"terraces": [t for t in L["terraces"] if t["unit"] == "A"]})
    for r in L["rooms"]:
        if r["unit"] == "A" and r["use"] == "residence": room_label(sh, r, size=12)
    draw_furniture(sh, {"furniture": [f for f in L["furniture"] if f["room"].startswith("A.")]})
    for f in L["furniture"]:
        if f["room"].startswith("A."):
            for z in f["clearance"]: sh.rect(z["rect"], fill="#38bdf8", op=0.15, stroke="#0284c7", sw=0.6, dash="3,2")
    draw_walls(sh, {"walls": [w for w in L["walls"] if w["id"].startswith(("A.", "EXT.", "DM.HALL", "CORE.STAIR"))]}, sweep_fill=True, door_labels=True)
    draw_checks(sh, FIRST["RES"]["label"], only_kinds=("res_main", "bed_side", "bed_end", "kitchen", "terrace", "door_bath", "door_res"))
    sh.dim((-8.75, -0.6), (3.1, -0.6), "11.85 m（室內淨寬）", off=0.55)
    sh.dim((-8.75, -6.75), (-8.75, -0.6), "6.15 m", off=-0.4, horizontal=False)
    ar = (GEO or {}).get("area_detail", {}).get("A")
    if ar:
        sh.notes = [f"室內淨面積合計 {ar['exact_m2']} m² = {ar['exact_ping']} 坪（≥ 20 坪）"] + \
                   [f"{x['name'].replace('A戶 ', '')}：{x['m2']} m²（{x['ping']} 坪）" for x in ar["rooms"]] + \
                   [f"私人露台：{ar['terrace_m2']} m²（{ar['terrace_ping']} 坪，不計入室內）"]
    sh.legend = [("rect", "#bae6fd", "家具操作淨空（床側 0.8、床尾 1.0、廚房 1.2）"), ("rect", "#fde68a", "門扇開啟範圍"), ("line", C["ok"], "實測淨寬≥需求")]
    return sh

# ------------------------------------------------------------------ output
def find_browser():
    # Chrome first: Edge's headless screenshot exits 0 without writing a file on this machine
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if os.path.exists(p): return p
    return None

def write(sh, sub="plans"):
    d = os.path.join(OUT, sub); os.makedirs(d, exist_ok=True)
    name = sh.num + "_" + "".join(ch for ch in sh.title.split("（")[0].replace(" ", "_") if ch not in '\\/:*?"<>|')
    p = os.path.join(d, name + ".svg")
    with open(p, "w", encoding="utf-8") as fh: fh.write(sh.svg())
    return p, (sh.W, sh.H)

def to_png(svg, size, browser):
    """Headless Chrome screenshot of the SVG (copied to an ASCII temp path; the browser CLI mishandles CJK paths)."""
    png = svg[:-4] + ".png"; tmp = os.path.join(os.environ.get("TEMP", OUT), "v3_drawings"); os.makedirs(tmp, exist_ok=True)
    ts, tp = os.path.join(tmp, "sheet.svg"), os.path.join(tmp, "sheet.png")
    shutil.copyfile(svg, ts)
    if os.path.exists(tp): os.remove(tp)
    cmd = [browser, "--headless", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={os.path.join(tmp, 'profile')}",
           "--force-device-scale-factor=1.5", f"--window-size={size[0]},{size[1]}", "--default-background-color=ffffffff",
           f"--screenshot={tp}", "file:///" + ts.replace("\\", "/")]
    subprocess.run(cmd, capture_output=True, timeout=120)
    if not os.path.exists(tp): return None
    shutil.move(tp, png); return png

def res_check_notes(L):
    """A-104-K panel: room dimensions, unified furniture sizes and the assumptions behind the target-plan translation."""
    n = []
    for r in L["rooms"]:
        if r["use"] not in ("residence", "terrace"): continue
        dims = "、".join(f"{q[2] - q[0]:.2f}×{q[3] - q[1]:.2f}" for q in r["rects"])
        n.append(f"{r['name']}：{r['area_m2']:.2f} m²（{r['area_ping']:.2f} 坪）；矩形 {dims} m")
    fs = L.get("furniture_sizes", {})
    used = {}
    for f in L["furniture"]:
        if f["type"] in fs: used.setdefault(f["type"], set()).add(f["id"][0])
    n.append("同類家具統一尺寸（長×寬 m，A／B 共用，只旋轉或鏡像）：")
    for k, v in fs.items(): n.append(f"　{k}　{v[0]} × {v[1]}　（使用：{'、'.join(sorted(used.get(k, [])))} 戶）")
    n += ["假設值 1：目標圖為示意圖，比例由核心反推（樓梯間 3.40 m、電梯井 x −3.0…3.0 m）約 65.5 px = 1 m；其餘尺寸以此換算再取整到 5 cm。",
          "假設值 2：家具尺寸取常用規格（上列），非由目標圖量得；目標圖兩戶同類家具畫法大小不一，依指示統一。",
          "假設值 3：陽台依目標圖做成內凹陽台（A 3.90×1.35、B 1.30×6.00 m），面積不足規格「約 6 坪」→ 面積檢查 FAIL，待使用者決定。",
          "偏差 1：A 戶大門中心由目標圖約 x −1.9 m 移到 x −2.75 m，避免正對電梯 1 門（規格：電梯門不得正對住戶入口）。",
          "偏差 2：B 戶衣櫃由右牆移到主臥南牆右段；放右牆時床東側到衣櫃的斜向淨距只有 0.56 m，r = 0.40 m 人物無法到床邊。",
          "偏差 3：B 戶電視櫃上移 0.5 m，讓客廳到廚房保留 ≥ 1.2 m 通道（目標圖位置只剩約 0.7 m）。"]
    return n

def main():
    import plan_presentation as PP
    import sys as _s
    sheets = [(elevation(True), "building"), (elevation(False), "building"), (section(), "building"), (core_plan(), "core"),
              (stair_detail(), "core"), (lift_detail(), "core"), (overlay(), "core"), (unit_detail(), "plans")]
    for t in ("LOBBY", "REC", "OFFICE", "RES", "ROOF"):
        sheets.append((plan_sheet(t, "plan"), "plans"))
        for k in ("circ", "furn", "door", "clear", "coll", "nav"): sheets.append((plan_sheet(t, k), "analysis"))
    br = find_browser(); out = []
    for sh, sub in sheets:
        svg, size = write(sh, sub)
        png = to_png(svg, size, br) if br else None
        out.append((os.path.relpath(svg, ROOT), os.path.relpath(png, ROOT) if png else ("PNG FAILED（瀏覽器截圖未產生檔案）" if br else "PNG BLOCKED（找不到 Chrome/Edge）")))
    # A-104 presentation sheet + comparison with the target
    _mod = _s.modules[__name__]
    psh = PP.present_sheet(_mod); svg, size = write(psh, "plans"); png = to_png(svg, size, br) if br else None
    out.append((os.path.relpath(svg, ROOT), os.path.relpath(png, ROOT) if png else "PNG FAILED"))
    tgt = os.path.join(ROOT, "references", "A104_目標配置.png")
    if png and os.path.exists(tgt):
        cs, csz = PP.compare_svg(tgt, png, os.path.join(OUT, "plans", "A-104-R_目標配置對照圖.svg"))
        cp = to_png(cs, csz, br)
        out.append((os.path.relpath(cs, ROOT), os.path.relpath(cp, ROOT) if cp else "PNG FAILED"))
    with open(os.path.join(OUT, "INDEX.json"), "w", encoding="utf-8") as fh: json.dump(out, fh, ensure_ascii=False, indent=1)
    return out

if __name__ == "__main__":
    for s, p in main(): print(s, "|", p)
