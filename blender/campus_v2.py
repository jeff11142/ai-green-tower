# Campus v2 — 無柱化結構＋寫實植栽置換（exec 進 build_office.py 的 globals，於 interior.py 之後）
#
# 結構邏輯（詳見 specifications/COLUMN_FREE_ARCHITECTURE_SPEC.md）：
#   * 室內不設任何柱：原 7.2 m 格線上的 16 支室內柱全部移除，垂直載重改由
#     (1) 核心筒剪力牆（樓梯＋電梯＋設備管道＋廁所，各層完全對齊）
#     (2) 立面結構柱（設於玻璃帷幕外側，與帷幕豎框整合）
#     承擔；跨距由 500 mm 後拉預力平板＋埋設於板內的寬扁梁（band beam）跨越，不降低淨高。
#   * 退縮立面（上層玻璃線較下層內縮 2.0 m／1.5 m）由板內轉換扁梁承接，記錄於 STRUCT。
# 植栽邏輯（詳見 specifications/VEGETATION_ASSET_SPEC.md）：
#   * VEG_FLOORS 內的樓層，所有程序化植物呼叫（plant / planter_box / tree / pot_plant / bush_row / vines）
#     不再產生幾何，而是記錄放置需求；建模完成後以 Linked Collection Instance 引用
#     blender/assets/vegetation_library.blend 的 PROD_* 成品。
#   * 資產庫沒有的物種：第二階段經使用者同意（2026-12-03「找不到的植物直接找可以使用的替代」），
#     改用資產庫中「形態與用途最接近」的寫實資產替代，並逐筆記錄於 SUBSTITUTES（不使用簡易模型）。
import json, os

ROOT = r"C:\video\素材\ai-office-building"
VEG_LIB = os.path.join(ROOT, "blender", "assets", "vegetation_library.blend")
VEG_FLOORS = {f"F{k}" for k in range(1, 9)} | {"Roof", "Site"}   # 第二階段：全棟（第一階段僅 F4，已驗收）
EXPORT_WEB = False           # 網頁模型另行處理（連結式寫實植栽不適合直接匯出 glTF）

CORE = (-4.0, 1.2, 4.0, 11.2)          # 8.0 x 10.0 m，所有樓層相同；北側貼齊帷幕
CW = 0.3                               # 剪力牆厚
STAIR_IN = (-3.7, 1.5, 0.0, 10.9)      # 樓梯間淨空 3.7 m（2 x 1.8 m 梯段＋0.1 m 中央隔牆）
LIFTS = [(0.2, 1.5, 1.9, 3.6), (2.0, 1.5, 3.7, 3.6)]     # 兩部電梯井 1.7 x 2.1 m（向南開門）
SERVICE = (0.2, 3.8, 3.7, 10.9)        # 廁所＋設備管道間
STAIR_DOOR = (-3.6, -2.4)              # 南面樓梯門 1.2 m
LIFT_DOORS = [(0.6, 1.5), (2.4, 3.3)]
SERVICE_DOOR = (3.95, 4.85)            # 東面廁所門（y 範圍）
LOBBY = (-4.0, -2.9, 4.0, CORE[1])     # 電梯廳淨深 4.1 m
COLS = []                              # 舊室內柱格線（已取消）
STRUCT = []                            # 所有結構構件紀錄（供 StructuralGrid.json 與驗證）
VEG = []                               # 植栽放置需求
BLOCKED = []                           # 無法以寫實資產滿足的需求
SUBSTITUTES = []                       # 經使用者同意的物種替代紀錄
LAYOUT = {}                            # 各辦公層的實際房間配置（供驗證）
def _sub(g, requested, used, reason, **kw):
    SUBSTITUTES.append(dict(floor=g, requested=requested, used=used, reason=reason, **kw))
_vr = random.Random(20261203)

def _rec(kind, floor, x0, y0, x1, y1, z0, z1, **kw):
    STRUCT.append(dict(kind=kind, floor=floor, bbox=[round(v, 3) for v in (x0, y0, x1, y1, z0, z1)], **kw))

def _floor_of_z(z0):
    for k in range(1, NF + 2):
        if abs(zf(k) - z0) < 0.6: return k
    return None

# ------------------------------------------------------------------ structure
def columns(g, z0, z1, r, excl):
    """No interior columns (column-free floor plates)."""
    return

def slab_with_hole(g, m, r, z0, z1, hole=None):
    """Slab minus any number of rectangular openings (core shafts + optional extra hole)."""
    holes = [h for h in ([hole] if hole else []) + [STAIR_IN] + LIFTS if overlaps(r, h)]
    xs = sorted({r[0], r[2]} | {v for h in holes for v in (h[0], h[2]) if r[0] < v < r[2]})
    for xa, xb in zip(xs, xs[1:]):
        cut = sorted((max(h[1], r[1]), min(h[3], r[3])) for h in holes if h[0] <= xa and h[2] >= xb)
        y = r[1]
        for (ha, hb) in cut:
            if ha > y: A.box(g, m, xa, y, z0, xb, ha, z1)
            y = max(y, hb)
        if y < r[3]: A.box(g, m, xa, y, z0, xb, r[3], z1)

def _wall_x(g, x0, x1, y0, y1, z0, z1, openings=(), m="concrete", sill=2.3):
    """Wall slab spanning x (horizontal in plan); openings = [(a, b)] along x."""
    cur = x0
    for a, b in sorted(openings):
        if a > cur: A.box(g, m, cur, y0, z0, a, y1, z1)
        A.box(g, m, a, y0, z0 + sill, b, y1, z1); cur = b
    if cur < x1: A.box(g, m, cur, y0, z0, x1, y1, z1)

def _wall_y(g, y0, y1, x0, x1, z0, z1, openings=(), m="concrete", sill=2.3):
    cur = y0
    for a, b in sorted(openings):
        if a > cur: A.box(g, m, x0, cur, z0, x1, a, z1)
        A.box(g, m, x0, a, z0 + sill, x1, b, z1); cur = b
    if cur < y1: A.box(g, m, x0, cur, z0, x1, y1, z1)

def stair_flights(g, z0, h, last=False):
    """Two-flight switchback inside STAIR_IN: flight 1 rises north (west lane), flight 2 rises south (east lane).
    Landings: floor landing y 1.5–3.5 (2.0 m), half landing at the north end (2.0 m)."""
    sx0, sy0, sx1, sy1 = STAIR_IN
    xm = (sx0 + sx1)/2
    n = max(2, round(h/0.175)); n += n % 2
    rise = h/n; tread = 0.28; half = n//2
    run = (half - 1)*tread
    ys = sy0 + 2.0                                   # first riser
    A.box(g, "concrete_dark", sx0, sy0, z0 - 0.25, sx1, ys, z0)          # floor landing
    if last: return
    for i in range(half):                            # flight 1 (west lane), rising +y
        y = ys + i*tread
        A.box(g, "stone_floor", sx0, y, z0 + i*rise, xm - 0.05, y + tread, z0 + (i + 1)*rise)
    zl = z0 + half*rise; yl = ys + run
    A.box(g, "concrete_dark", sx0, yl, zl - 0.25, sx1, min(sy1, yl + 2.0), zl)   # half landing
    for i in range(half):                            # flight 2 (east lane), rising -y
        y = yl - i*tread
        A.box(g, "stone_floor", xm + 0.05, y - tread, zl + i*rise, sx1, y, zl + (i + 1)*rise)
    A.box(g, "white", xm - 0.05, ys, z0, xm + 0.05, yl, zl + h/2 + 1.0)   # centre guard wall
    _rec("stair", g, sx0, sy0, sx1, min(sy1, yl + 2.0), z0, z0 + h, risers=n, riser_m=round(rise, 4),
         tread_m=tread, flight_width_m=round(xm - 0.05 - sx0, 3), landing_depth_m=2.0)

def core(g, z0, z1, lobby=False):
    """Reinforced-concrete core: shear walls + stair + 2 lifts + services. Identical footprint on every floor."""
    x0, y0, x1, y1 = CORE
    k = _floor_of_z(z0) or 1
    _wall_x(g, x0, x1, y0, y0 + CW, z0, z1, [STAIR_DOOR] + LIFT_DOORS)          # south (lobby) wall
    A.box(g, "concrete", x0, y1 - CW, z0, x1, y1, z1)                            # north wall
    A.box(g, "concrete", x0, y0 + CW, z0, x0 + CW, y1 - CW, z1)                   # west wall
    _wall_y(g, y0 + CW, y1 - CW, x1 - CW, x1, z0, z1, [SERVICE_DOOR], sill=2.2)   # east wall
    A.box(g, "concrete", 0.0, y0 + CW, z0, 0.2, y1 - CW, z1)                      # stair / lift spine wall
    A.box(g, "concrete", 1.9, y0 + CW, z0, 2.0, 3.6, z1)                          # lift divider
    A.box(g, "concrete", 0.2, 3.6, z0, x1 - CW, 3.8, z1)                          # lift back wall
    A.box(g, "concrete", 0.2, 7.2, z0, x1 - CW, 7.35, z1)                         # WC / MEP riser separation
    for a, b in LIFT_DOORS:                                                       # lift doors + call panel
        A.box(g, "metal", a + 0.02, y0 - 0.03, z0 + 0.01, b - 0.02, y0 + 0.02, z0 + 2.28)
        A.box(g, "frame", a - 0.08, y0 - 0.05, z0, a, y0, z0 + 2.38)
        A.box(g, "frame", b, y0 - 0.05, z0, b + 0.08, y0, z0 + 2.38)
        A.box(g, "frame", a - 0.08, y0 - 0.05, z0 + 2.3, b + 0.08, y0, z0 + 2.38)
        A.box(g, "screen", b + 0.18, y0 - 0.03, z0 + 1.1, b + 0.26, y0, z0 + 1.3)
    a, b = STAIR_DOOR                                                            # stair fire door (held open)
    A.box(g, "frame", a - 0.06, y0 - 0.04, z0, a, y0 + CW, z0 + 2.36)
    A.box(g, "frame", b, y0 - 0.04, z0, b + 0.06, y0 + CW, z0 + 2.36)
    A.rbox(g, "metal", a + 0.03, y0 + CW + 0.55, z0 + 0.01, 1.12, 0.05, 2.25, math.pi/2)
    # stair to the next level (none above the top floor)
    h = zf(k + 1) - zf(k) if k <= NF else 0
    stair_flights(g, z0, h, last=(k >= NF))
    _rec("core_shear_walls", g, x0, y0, x1, y1, z0, z1, wall_t=CW)
    for i, L in enumerate(LIFTS): _rec("lift_shaft", g, *L, z0, z1, id=f"L{i+1}")
    _rec("service_shaft", g, *SERVICE, z0, z1)

FC_W, FC_D = 0.30, 0.40      # façade column section (along façade x depth outward)

def facade_columns(g, r, z0, z1, spacing=7.2):
    """Structural mullion-columns on the exterior side of the curtain wall (never inside the glass line)."""
    x0, y0, x1, y1 = r
    k = _floor_of_z(z0)
    def along(a, b):
        pts = [a, b]
        v = math.ceil((a + 0.9)/spacing)*spacing
        while v < b - 0.9:
            pts.append(v); v += spacing
        return sorted(set(round(p, 3) for p in pts))
    off = 0.07
    for x in along(x0, x1):
        for (yy, s) in ((y0, -1), (y1, 1)):
            ya, yb = (yy - off - FC_D, yy - off) if s < 0 else (yy + off, yy + off + FC_D)
            A.box(g, "frame", x - FC_W/2, ya, z0, x + FC_W/2, yb, z1)
            _rec("facade_column", g, x - FC_W/2, ya, x + FC_W/2, yb, z0, z1, side="S" if s < 0 else "N")
    for y in along(y0, y1)[1:-1]:
        for (xx, s) in ((x0, -1), (x1, 1)):
            xa, xb = (xx - off - FC_D, xx - off) if s < 0 else (xx + off, xx + off + FC_D)
            A.box(g, "frame", xa, y - FC_W/2, z0, xb, y + FC_W/2, z1)
            _rec("facade_column", g, xa, y - FC_W/2, xb, y + FC_W/2, z0, z1, side="W" if s < 0 else "E")
    if k and k >= 2:
        lo = G(k - 1) if k - 1 >= 2 else G(1)
        for side, a, b in (("E", lo[2], x1), ("S", lo[1], y0)):
            if abs(a - b) > 0.05:
                _rec("transfer_band_beam", g, *(r if side == "E" else r), z0 - SLAB_T, z0,
                     side=side, offset_m=round(abs(a - b), 2), note="上層立面柱內退，以板內寬扁梁轉換")

_floor_exterior_v1 = floor_exterior
def floor_exterior(k):
    _floor_exterior_v1(k)
    facade_columns(f"F{k}", G(k), zf(k), zf(k + 1) - SLAB_T)

_lobby_exterior_v1 = lobby_exterior
def lobby_exterior():
    _lobby_exterior_v1()
    facade_columns("F1", G(1), 0.0, 6.5)

# ------------------------------------------------------------------ door log (for clear-width validation)
DOORS = []
_wall_v1, _glass_wall_v1 = wall, glass_wall
def _log_doors(g, z, ax, ay, bx, by, doors, kind, frame):
    horiz = abs(by - ay) < 1e-6
    o = min(ax, bx) if horiz else min(ay, by)
    for (dd, w) in doors:
        c = o + dd + w/2
        DOORS.append(dict(floor=g, kind=kind, axis="x" if horiz else "y", x=round(c if horiz else ax, 3),
                          y=round(ay if horiz else c, 3), opening_m=round(w, 3), leaf_t=frame))
def wall(g, z, ax, ay, bx, by, doors=(), t=0.12, h=WALL_H, m="wall", door_m="door_red", swing=1):
    _log_doors(g, z, ax, ay, bx, by, doors, "solid", 0.045)
    return _wall_v1(g, z, ax, ay, bx, by, doors, t, h, m, door_m, swing)
def glass_wall(g, z, ax, ay, bx, by, doors=(), h=WALL_H, step=1.2):
    _log_doors(g, z, ax, ay, bx, by, doors, "glass", 0.0)
    return _glass_wall_v1(g, z, ax, ay, bx, by, doors, h, step)

# ------------------------------------------------------------------ vegetation requests
def _veg(g, product, x, y, z, rot=None, s=1.0, src="", note=""):
    VEG.append(dict(floor=g, product=product, x=round(x, 3), y=round(y, 3), z=round(z, 3),
                    rot=round(_vr.uniform(0, math.tau) if rot is None else rot, 4), scale=round(s, 3), source_fn=src, note=note))

_plant_v1, _planter_box_v1, _tree_v1 = plant, planter_box, tree
_pot_plant_v1, _bush_row_v1, _vines_v1 = pot_plant, bush_row, vines

def plant(g, x, y, z, kind=None, s=1.0):
    if g not in VEG_FLOORS: return _plant_v1(g, x, y, z, kind, s)
    kind = kind or _vr.choice(["tall", "snake", "round"])
    if kind == "tall":
        p = "IND_MoneyTree_L" if s >= 1.15 else _vr.choice(["IND_MoneyTree_M", "IND_MoneyTree_S", "IND_FloorPlant_Terracotta"])
        _veg(g, p, x, y, z, s=1.0, src="plant:tall")
    elif kind == "snake":
        _sub(g, "虎尾蘭 Sansevieria", "IND_FloorPlant_Terracotta（potted_plant_01 扇葉直立觀葉）",
             "同為直立葉形、耐陰的辦公室落地盆栽", x=x, y=y)
        _veg(g, "IND_FloorPlant_Terracotta", x, y, z, s=1.0, src="plant:snake", note="SUBSTITUTE: Sansevieria")
    else:
        _veg(g, _vr.choice(["IND_Calathea_Bowl", "IND_Variegated_Terracotta", "IND_Anthurium_Pot", "IND_Fern_Bowl"]),
             x, y, z, src="plant:round")

def planter_box(g, z, x0, y0, x1, y1, h=0.75):
    if g not in VEG_FLOORS: return _planter_box_v1(g, z, x0, y0, x1, y1, h)
    along_x = (x1 - x0) >= (y1 - y0)
    L = (x1 - x0) if along_x else (y1 - y0)
    c = x0 if along_x else y0
    while L >= 1.95:
        p, l = ("IND_Trough_3m", 3.0) if L >= 2.95 else ("IND_Trough_2m", 2.0)
        if along_x: _veg(g, p, c + l/2, (y0 + y1)/2, z, rot=0.0, src="planter_box")
        else: _veg(g, p, (x0 + x1)/2, c + l/2, z, rot=math.pi/2, src="planter_box")
        c += l + 0.05; L -= l + 0.05

def tree(g, x, y, z, h=6.0, crown=2.0, sub=2):
    if g not in VEG_FLOORS: return _tree_v1(g, x, y, z, h, crown, sub)
    if g == "Site" and _vr.random() < 0.4:            # mix two species on the site so the forest is not a clone field
        _veg(g, "OUT_Tree_Coastal", x, y, z, s=min(h/3.36, 2*crown/3.9)*_vr.uniform(0.92, 1.08), src="tree")
        return
    s = min(h/4.544, 2*crown/2.845)
    _veg(g, "OUT_Tree_Burkea", x, y, z, s=s*(_vr.uniform(0.92, 1.08) if g == "Site" else 1.0), src="tree")

_lobby_tree_v1 = lobby_tree
def lobby_tree(g, x, y, z):
    """Atrium tree: fiddle-leaf fig / bird of paradise / olive are not available as realistic assets →
    approved substitute = IND_LandscapeTree_XL (5.2 m tree in a 1.9 m charcoal planter; 7 m atrium only)."""
    if g not in VEG_FLOORS: return _lobby_tree_v1(g, x, y, z)
    _sub(g, "琴葉榕／天堂鳥／橄欖樹（大廳大型植栽）", "IND_LandscapeTree_XL（野丁香，5.2 m，附 1.9 m 纖維石盆）",
         "同為挑高大廳的大型主景樹；高度與冠幅配合 6.5 m 淨高", x=x, y=y)
    _veg(g, "IND_LandscapeTree_XL", x, y, z, src="lobby_tree", note="SUBSTITUTE: atrium species")

_green_wall_v1 = green_wall
GW_SPECIES = [("SRC_fern_02_a", 0.55), ("SRC_fern_02_b", 0.5), ("SRC_fern_02_c", 0.55), ("SRC_fern_02_d", 0.5),
              ("SRC_calathea_orbifolia_01_b", 0.7), ("SRC_calathea_orbifolia_01_c", 0.7),
              ("SRC_anthurium_botany_01_c", 0.75), ("SRC_anthurium_botany_01_d", 0.75)]
def green_wall(g, x_face, y0, y1, z0, z1):
    """Living wall on a vertical face (plants grow out towards −x): felt pocket panel + realistic plants
    from the vegetation library, tilted 60° out of the wall, staggered rows, random species/rotation."""
    if g not in VEG_FLOORS: return _green_wall_v1(g, x_face, y0, y1, z0, z1)
    A.box(g, "concrete_dark", x_face - 0.06, y0, z0, x_face, y1, z1)              # felt / irrigation panel
    A.box(g, "wood", x_face - 0.25, y0 - 0.1, 0.0 if z0 < 1 else z0 - 0.4, x_face, y1 + 0.1, z0)   # plinth
    row = 0; zz = z0 + 0.25
    while zz < z1 - 0.2:
        yy = y0 + 0.22 + (0.2 if row % 2 else 0.0)
        while yy < y1 - 0.15:
            n, s = _vr.choice(GW_SPECIES)
            VEG.append(dict(floor=g, product=n, x=round(x_face - 0.03, 3), y=round(yy + _vr.uniform(-0.04, 0.04), 3),
                            z=round(zz, 3), rot=round(_vr.uniform(0, math.tau), 4), scale=round(s*_vr.uniform(0.85, 1.1), 3),
                            tilt=-math.radians(60), source_fn="green_wall", note="wall-mounted"))
            yy += 0.4
        zz += 0.42; row += 1

def pot_plant(g, x, y, z, s=1.0):
    if g not in VEG_FLOORS: return _pot_plant_v1(g, x, y, z, s)
    _veg(g, "IND_MoneyTree_L", x, y, z, src="pot_plant")

def bush_row(g, xa, ya, xb, yb, z, step=0.6, r=0.42, flowers=True):
    if g not in VEG_FLOORS: return _bush_row_v1(g, xa, ya, xb, yb, z, step, r, flowers)
    L = math.hypot(xb - xa, yb - ya); t = 0.0
    while t <= L:
        f = t/L if L else 0
        x = xa + (xb - xa)*f + _vr.uniform(-0.06, 0.06); y = ya + (yb - ya)*f + _vr.uniform(-0.06, 0.06)
        if flowers and _vr.random() < 0.15:
            for q in range(3):
                _veg(g, f"OUT_Flower_Gazania_{_vr.choice('abcdefgh')}", x + _vr.uniform(-0.15, 0.15), y + _vr.uniform(-0.12, 0.12), z, src="bush_row:flower")
        elif _vr.random() < 0.2:
            _veg(g, f"OUT_Grass_{_vr.choice(['mid_a', 'mid_b', 'mid_c', 'large_a', 'large_b'])}", x, y, z, s=_vr.uniform(0.8, 1.0), src="bush_row:grass")
        else:
            _veg(g, f"OUT_Shrub_Searsia_{_vr.choice('abcdefg')}", x, y, z, s=r/0.42*_vr.uniform(0.5, 0.62), src="bush_row:hedge")
        t += _vr.uniform(0.42, 0.62)

def vines(g, xa, ya, xb, yb, ztop, step=0.75):
    """Hanging ivy is not available as a realistic asset → approved substitute: trailing periwinkle (Vinca,
    a real trailing groundcover) planted along the outer lip of the edge planter above, spilling over the edge."""
    if g not in VEG_FLOORS: return _vines_v1(g, xa, ya, xb, yb, ztop, step)
    z = ztop + SLAB_T + 0.9 - 0.05                       # soil level of the planter_edge on this slab edge
    L = math.hypot(xb - xa, yb - ya); ux, uy = (xb - xa)/L, (yb - ya)/L
    nx, ny = -uy, ux                                      # inward normal (planters sit on the inner side)
    if (nx, ny) == (0.0, -1.0) or nx > 0.5: nx, ny = -nx, -ny
    _sub(g, "垂吊藤蔓（常春藤類）", "OUT_Flower_Periwinkle_*（長春花，蔓性地被）",
         "蔓性植物沿植栽槽外緣種植、向外垂覆，取代垂吊藤蔓", line=[xa, ya, xb, yb])
    t = 0.55                                             # stay inside the planter (corners have no box)
    while t < L - 0.65:
        x = xa + ux*t + nx*0.16; y = ya + uy*t + ny*0.16
        _veg(g, f"OUT_Flower_Periwinkle_{_vr.choice(['01', '02', '03', '04', '05', '06'])}", x, y, z,
             s=_vr.uniform(1.0, 1.4), src="vines:periwinkle", note="SUBSTITUTE: trailing ivy")
        t += _vr.uniform(0.28, 0.5)

# ------------------------------------------------------------------ instancing after A.build
def place_vegetation(parents):
    need = sorted({v["product"] for v in VEG})
    if not need: return []
    for lib in list(bpy.data.libraries):                     # reset() may have emptied a previously linked copy
        if os.path.basename(lib.filepath) == os.path.basename(VEG_LIB): bpy.data.libraries.remove(lib)
    with bpy.data.libraries.load(VEG_LIB, link=True) as (src, dst):
        dst.collections = [n if n.startswith("SRC_") else f"PROD_{n}" for n in need
                           if (n if n.startswith("SRC_") else f"PROD_{n}") in src.collections]
    cols = {(c.name if c.name.startswith("SRC_") else c.name[5:]): c for c in dst.collections if c}
    vc = bpy.data.collections.get("VEG_INSTANCES") or bpy.data.collections.new("VEG_INSTANCES")
    if vc.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(vc)
    out = []
    for i, v in enumerate(VEG):
        c = cols.get(v["product"])
        if c is None:
            BLOCKED.append(dict(floor=v["floor"], requested=v["product"], reason="資產庫缺少此成品")); continue
        e = bpy.data.objects.new(f"VEG_{v['floor']}_{i:03d}_{v['product']}", None)
        e.instance_type = "COLLECTION"; e.instance_collection = c
        e.location = (v["x"], v["y"], v["z"]); e.scale = (v["scale"],)*3
        if v.get("tilt"):      # wall-mounted: spin about the plant's own axis, then tilt out of the wall (−x)
            e.rotation_mode = "ZYX"; e.rotation_euler = (0.0, v["tilt"], v["rot"])
        else: e.rotation_euler.z = v["rot"]
        e["veg_product"] = v["product"]; e["floor"] = v["floor"]
        vc.objects.link(e)
        e.parent = parents[v["floor"]]
        out.append(e)
    return out

def write_v2_records():
    os.makedirs(os.path.join(ROOT, "blueprints"), exist_ok=True)
    with open(os.path.join(ROOT, "blueprints", "_build_records.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(core=CORE, stair=STAIR_IN, lifts=LIFTS, service=SERVICE, lobby=LOBBY, stair_door=STAIR_DOOR,
                       lift_doors=LIFT_DOORS, service_door=SERVICE_DOOR, pl=PL, veg_floors=sorted(VEG_FLOORS),
                       struct=STRUCT, doors=DOORS, veg=VEG, blocked=BLOCKED, substitutes=SUBSTITUTES,
                       layout=LAYOUT), fh, ensure_ascii=False, indent=1)
