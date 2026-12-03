"""AI Green Tower V3.1 — building blueprint (Single Source of Truth).

Pure Python (no Blender needed). Defines the fixed vertical core, every floor type's walls, openings,
doors, rooms, terraces, proxy furniture, interaction anchors, required clear widths and required paths,
and the dynamic floor stack. `python scripts/blueprint_v3.py` writes blueprints/*.json; every other
script (Blender build, validation, drawings) reads those JSON files — never its own coordinates.

Coordinates: Blender, metres. X = left/right (−X = left when facing the front), Y = front/back
(front façade at −Y), Z = up, origin = centre of the 1F finished floor. Rects are [x0, y0, x1, y1].
"""
import json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(ROOT, "blueprints")
PING = 3.305785                      # 1 坪 in m²
VERSION = "V3.1-PH2-2026-12-03"

# ------------------------------------------------------------------ global dimensions
OUTER = [-9.0, -7.0, 9.0, 7.0]       # 18 m × 14 m building body (outer face of exterior walls)
EXT_T, CORE_T, DEMISE_T, PART_T, GLASS_T = 0.25, 0.20, 0.20, 0.12, 0.12
INNER = [OUTER[0] + EXT_T, OUTER[1] + EXT_T, OUTER[2] - EXT_T, OUTER[3] - EXT_T]   # [-8.75, -6.75, 8.75, 6.75]
SLAB_T = 0.32
FLOOR_TYPES = {
    #            floor-to-floor, plenum above ceiling, use
    "LOBBY":  dict(h=6.0, plenum=0.30, name="接待中心"),
    "REC":    dict(h=4.8, plenum=0.40, name="娛樂中心"),
    "OFFICE": dict(h=4.5, plenum=0.50, name="專案辦公室"),
    "RES":    dict(h=4.2, plenum=0.30, name="員工住宅（雙戶）"),
    "ROOF":   dict(h=3.6, plenum=0.0, name="空中花園"),        # h = penthouse (stair / lift lobby) height
}
for t in FLOOR_TYPES.values():
    t["ceiling_z"] = round(t["h"] - SLAB_T - t["plenum"], 3) if t["plenum"] else None
    t["clear_height"] = t["ceiling_z"]

# ------------------------------------------------------------------ fixed vertical core
LANE_W = 1.60                         # 1.50 m clear between handrails (rails project 0.05 m from each wall face)
STAIR_IN = [INNER[0], -0.49, INNER[0] + 2*LANE_W + 0.20, INNER[3]]          # [-8.75, -0.49, -5.35, 6.75]
STAIR_LANE_W = [STAIR_IN[0], STAIR_IN[0] + LANE_W]                           # flights rising +Y
STAIR_WELL = [STAIR_IN[0] + LANE_W, STAIR_IN[0] + LANE_W + 0.20]             # centre wall
STAIR_LANE_E = [STAIR_WELL[1], STAIR_IN[2]]                                  # flights rising −Y
LANDING_D = 1.80
FRONT_LANDING = [STAIR_IN[0], STAIR_IN[1], STAIR_IN[2], STAIR_IN[1] + LANDING_D]   # floor landing (y −0.49…1.31)
STAIR_WALL_E = [STAIR_IN[2], STAIR_IN[1] - CORE_T, STAIR_IN[2] + CORE_T, INNER[3]]
STAIR_WALL_S = [STAIR_IN[0], STAIR_IN[1] - CORE_T, STAIR_IN[2] + CORE_T, STAIR_IN[1]]
STAIR_DOOR = dict(center=0.60, clear=1.20)             # on the east stair wall, opening into the public hall
TREAD = 0.28

LIFT_SHAFT = {"A": [-3.0, 3.75, -0.2, INNER[3]], "B": [0.2, 3.75, 3.0, INNER[3]]}   # 2.8 × 3.0 m each
LIFT_CAR_IN = {"A": [-2.6, 3.95, -0.6, 6.15], "B": [0.6, 3.95, 2.6, 6.15]}         # 2.0 × 2.2 m car interior
LIFT_DOOR = {"A": dict(center=-1.6, clear=1.2), "B": dict(center=1.6, clear=1.2)}
LIFT_CORE = [-3.2, 3.55, 3.2, INNER[3]]
LIFT_WALLS = {"W": [-3.2, 3.55, -3.0, INNER[3]], "E": [3.0, 3.55, 3.2, INNER[3]],
              "S": [-3.2, 3.55, 3.2, 3.75], "MID": [-0.2, 3.75, 0.2, INNER[3]]}
MEP = [STAIR_WALL_E[2], 3.55, -3.2, INNER[3]]          # riser / services between stair and lifts
MEP_WALL_S = [MEP[0], 3.55, MEP[2], 3.75]
MEP_DOOR = dict(center=-4.25, clear=0.80)
LIFT_LOBBY = [-3.2, 0.55, 3.2, 3.55]                    # 3.0 m deep waiting area in front of both lifts
HALL = [STAIR_WALL_E[2], -0.50, 3.20, 3.55]             # public hall shared by every floor (stair door + lifts)
QUEUE = {"A": [-3.2, 1.20, -2.35, 3.45], "B": [2.35, 1.20, 3.2, 3.45]}
EXIT_ZONE = {"A": [-2.2, 2.15, -1.0, 3.55], "B": [1.0, 2.15, 2.2, 3.55]}
SLAB_OPENINGS = {"stair": [STAIR_IN[0], FRONT_LANDING[3], STAIR_IN[2], STAIR_IN[3]],
                 "lift_A": LIFT_SHAFT["A"], "lift_B": LIFT_SHAFT["B"], "mep_riser": [MEP[0] + 0.2, 4.0, MEP[2] - 0.2, 6.55]}
CORE_ANCHORS = {
    "STAIR_ENTRY": [-4.55, 0.60], "STAIR_EXIT": [-4.55, 0.60], "STAIR_LANDING": [-6.95, 0.40],
    "ELEVATOR_A_QUEUE": [-2.78, 2.30], "ELEVATOR_A_ENTRY": [-1.6, 3.30], "ELEVATOR_A_EXIT": [-1.6, 2.40],
    "ELEVATOR_B_QUEUE": [2.78, 2.30], "ELEVATOR_B_ENTRY": [1.6, 3.30], "ELEVATOR_B_EXIT": [1.6, 2.40],
    "ELEVATOR_A_CAR": [-1.6, 5.05], "ELEVATOR_B_CAR": [1.6, 5.05], "HALL_CENTER": [-0.8, 0.9],
}

def stair_plan(h, flights):
    """Riser count, riser height and flight geometry for one floor-to-floor height."""
    n = flights*math.ceil(h/0.18/flights)
    while h/n > 0.18: n += flights
    while h/(n - flights) <= 0.18 and h/(n - flights) >= 0.16 and (n - flights) % flights == 0 and False: n -= flights
    r = h/n; per = n//flights; run = (per - 1)*TREAD
    assert 0.16 <= r <= 0.18, (h, n, r)
    y0 = FRONT_LANDING[3]; y1 = y0 + run
    assert y1 + LANDING_D <= STAIR_IN[3] + 1e-6, ("stair box too short", h, y1)
    segs = []; z = 0.0
    for f in range(flights):
        lane = STAIR_LANE_W if f % 2 == 0 else STAIR_LANE_E
        up_y = f % 2 == 0
        segs.append(dict(flight=f + 1, lane=[lane[0], lane[1]], y_from=round(y0 if up_y else y1, 3), y_to=round(y1 if up_y else y0, 3),
                         z_from=round(z, 4), z_to=round(z + per*r, 4), risers=per, treads=per - 1))
        z += per*r
        if f < flights - 1:
            segs.append(dict(landing=("rear" if up_y else "front-mid"), rect=[STAIR_IN[0], y1, STAIR_IN[2], y1 + LANDING_D] if up_y
                             else [STAIR_IN[0], STAIR_IN[1], STAIR_IN[2], y0], z=round(z, 4)))
    return dict(h=h, flights=flights, risers=n, riser_m=round(r, 4), tread_m=TREAD, per_flight=per, run_m=round(run, 3),
                clear_width_m=round(LANE_W - 0.10, 3), landing_depth_m=LANDING_D, segments=segs)

STAIRS = {"LOBBY": stair_plan(6.0, 4), "REC": stair_plan(4.8, 2), "OFFICE": stair_plan(4.5, 2), "RES": stair_plan(4.2, 2)}

# ------------------------------------------------------------------ helpers for layouts
def door(id, center, clear, swing="in", hinge="a", kind="door", leaves=1, head=2.25, room_from=None, room_to=None):
    """Door in a wall: rough opening = clear + 2 × 0.05 frame. swing: side of the wall the leaf opens to
    ('+' = towards +axis normal, '-' = towards −axis normal, 'slide', 'none')."""
    return dict(id=id, type=kind, center=center, clear=clear, rough=[round(center - clear/2 - 0.05, 3), round(center + clear/2 + 0.05, 3)],
                swing=swing, hinge=hinge, leaves=leaves, head=head, frm=room_from, to=room_to)

def window(id, a, b, sill=0.45, head=2.9):
    return dict(id=id, type="window", rough=[a, b], sill=sill, head=head)

def wall(id, kind, rect, openings=(), h=None, group=None, cutaway="auto"):
    x0, y0, x1, y1 = rect
    axis = "x" if (x1 - x0) >= (y1 - y0) else "y"
    return dict(id=id, kind=kind, rect=[round(v, 3) for v in rect], axis=axis, openings=list(openings), h=h,
                group=group or {"ext": "WALL_EXTERIOR", "core": "WALL_CORE", "demise": "WALL_INTERIOR_PARTITIONS",
                                "partition": "WALL_INTERIOR_PARTITIONS", "glass": "WALL_INTERIOR_PARTITIONS",
                                "feature": "WALL_INTERIOR_PARTITIONS", "rail": "ARCH_BALCONIES"}[kind], cutaway=cutaway)

def room(id, name, rects, use, unit=None, target=None):
    a = sum((r[2] - r[0])*(r[3] - r[1]) for r in rects)
    return dict(id=id, name=name, rects=[[round(v, 3) for v in r] for r in rects], use=use, unit=unit,
                area_m2=round(a, 2), area_ping=round(a/PING, 2), target_ping=target)

def furn(id, type, rect, h, room, label=None, clear=(), anchors=(), rot=0.0, collide=True):
    return dict(id=id, type=type, rect=[round(v, 3) for v in rect], h=h, room=room, label=label or type,
                clearance=[dict(name=n, rect=[round(v, 3) for v in r], need=need) for n, r, need in clear],
                anchors=list(anchors), rot=rot, collide=collide)

def anchor(id, type, pos, rot, room, inter, clear=0.6, cap=1):
    return dict(id=id, type=type, pos=[round(pos[0], 3), round(pos[1], 3)], rot=rot, room=room, interaction=inter,
                required_clearance=clear, capacity=cap)

def plant(id, x, y, r, h, room, species, zone="planter"):
    return furn(id, "PLANT_PROXY", [x - r, y - r, x + r, y + r], h, room, f"植栽占位（{species}）",
                anchors=[], collide=True) | dict(species=species, plant_zone=zone)

def check(id, name, kind, need, axis, fixed, span, note=""):
    """Clear-width test. The free run is measured along `axis` and must contain the coordinate `fixed` (on that same axis);
    it is sampled at every position of the other axis inside `span` (5 cm steps). Result = minimum run. Doors: run along the
    wall axis through the door centre, sampled at the wall centre line → clear width between frames."""
    return dict(id=id, name=name, kind=kind, need=need, axis=axis, fixed=fixed, span=list(span), note=note)

def core_walls(t):
    W = [wall("CORE.STAIR.E", "core", STAIR_WALL_E, [door("D.STAIR", STAIR_DOOR["center"], STAIR_DOOR["clear"], swing="+", hinge="a",
                                                            room_from="STAIR", room_to="HALL")]),
         wall("CORE.STAIR.S", "core", STAIR_WALL_S),
         wall("CORE.LIFT.W", "core", LIFT_WALLS["W"]), wall("CORE.LIFT.E", "core", LIFT_WALLS["E"]),
         wall("CORE.LIFT.S", "core", LIFT_WALLS["S"], [door("D.LIFT.A", LIFT_DOOR["A"]["center"], 1.2, swing="slide", kind="lift_door", leaves=2, head=2.3),
                                                      door("D.LIFT.B", LIFT_DOOR["B"]["center"], 1.2, swing="slide", kind="lift_door", leaves=2, head=2.3)]),
         wall("CORE.LIFT.MID", "core", LIFT_WALLS["MID"]),
         wall("CORE.MEP.S", "core", MEP_WALL_S, [door("D.MEP", MEP_DOOR["center"], MEP_DOOR["clear"], swing="-", kind="service_door")])]
    return W

def ext_walls(front=(), back=(), left=(), right=()):
    x0, y0, x1, y1 = OUTER
    return [wall("EXT.FRONT", "ext", [x0, y0, x1, y0 + EXT_T], front, group="WALL_EXTERIOR_FRONT"),
            wall("EXT.BACK", "ext", [x0, y1 - EXT_T, x1, y1], back, group="WALL_EXTERIOR_BACK"),
            wall("EXT.LEFT", "ext", [x0, y0 + EXT_T, x0 + EXT_T, y1 - EXT_T], left, group="WALL_EXTERIOR_LEFT"),
            wall("EXT.RIGHT", "ext", [x1 - EXT_T, y0 + EXT_T, x1, y1 - EXT_T], right, group="WALL_EXTERIOR_RIGHT")]

def common_rooms():
    return [room("STAIR", "樓梯間", [STAIR_IN], "core"), room("LIFT_A", "電梯A", [LIFT_SHAFT["A"]], "core"),
            room("LIFT_B", "電梯B", [LIFT_SHAFT["B"]], "core"), room("MEP", "設備管道間", [[MEP[0], 3.75, MEP[2], MEP[3]]], "core")]

def core_checks(H):
    return [check("C.LOBBY_DEPTH_A", "電梯A等候區淨深", "elevator_lobby", 3.0, "y", 2.0, (-2.1, -1.1)),
            check("C.LOBBY_DEPTH_B", "電梯B等候區淨深", "elevator_lobby", 3.0, "y", 2.0, (1.1, 2.1)),
            check("C.STAIR_DOOR", "樓梯間入口淨寬", "door_public", 1.2, "y", STAIR_DOOR["center"], ((STAIR_WALL_E[0] + STAIR_WALL_E[2])/2,)*2),
            check("C.LIFT_A_DOOR", "電梯A門淨寬", "lift_door", 1.2, "x", LIFT_DOOR["A"]["center"], (3.62, 3.62)),
            check("C.LIFT_B_DOOR", "電梯B門淨寬", "lift_door", 1.2, "x", LIFT_DOOR["B"]["center"], (3.62, 3.62))]

# ------------------------------------------------------------------ floor layouts
def layout_lobby():
    W = core_walls("LOBBY") + ext_walls(
        front=[window("W.F1", -8.5, -1.75, 0.0, 5.0), door("D.MAIN", 0.0, 3.0, swing="slide", leaves=2, head=3.0, kind="entrance",
                                                          room_from="OUTSIDE", room_to="LOBBY"), window("W.F2", 1.75, 8.5, 0.0, 5.0)],
        back=[window("W.B1", 3.6, 8.5, 0.9, 2.6)],
        left=[window("W.L1", -6.4, -1.2, 0.0, 5.0)],
        right=[window("W.R1", -6.4, 1.0, 0.0, 5.0)])
    W += [wall("P.WC.S", "partition", [3.2, 3.89, INNER[2], 4.01], [door("D.WC1", 4.5, 0.9, swing="-", room_from="CORR_E", room_to="WC1"),
                                                                    door("D.WC2", 7.5, 0.9, swing="-", room_from="CORR_E", room_to="WC2")]),
          wall("P.WC.MID", "partition", [5.94, 4.01, 6.06, INNER[3]]),
          wall("F.DISPLAY", "feature", [4.6, 1.15, INNER[2], 1.35], h=3.2)]
    R = common_rooms() + [
        room("LOBBY", "挑高接待大廳（含主要通道）", [[-1.5, INNER[1], 3.2, 0.55], [-5.15, -0.5, 3.2, 0.55]], "public"),
        room("LIFT_LOBBY", "電梯廳", [LIFT_LOBBY], "public"),
        room("RECEPTION", "接待櫃檯／Agent 報到區", [[-6.0, -3.7, -1.5, -0.69]], "public"),
        room("WAITING", "訪客等候區", [[INNER[0], INNER[1], -3.6, -3.7]], "public"),
        room("TEMP_WORK", "未分配專案臨時工作區", [[INNER[0], -3.7, -6.0, -0.69]], "public"),
        room("PERMISSION", "Permission Request 授權處理區", [[3.2, INNER[1], INNER[2], 1.15]], "public"),
        room("CORR_E", "東側公共走廊", [[3.2, 1.35, INNER[2], 3.89]], "public"),
        room("WC1", "公共衛浴 1（無障礙）", [[3.2, 4.01, 5.94, INNER[3]]], "wc"),
        room("WC2", "公共衛浴 2", [[6.06, 4.01, INNER[2], INNER[3]]], "wc")]
    F = [furn("RCP.DESK", "RECEPTION_DESK", [-5.6, -2.6, -2.6, -1.95], 1.1, "RECEPTION", "精品接待櫃檯",
              anchors=[anchor("ANC.RCP.STAFF1", "ANCHOR_CHAIR", (-4.9, -1.3), 270, "RECEPTION", "work"),
                       anchor("ANC.RCP.STAFF2", "ANCHOR_CHAIR", (-3.3, -1.3), 270, "RECEPTION", "work"),
                       anchor("ANC.RCP.GUEST1", "ANCHOR_CHARACTER_SPAWN", (-4.1, -3.1), 90, "RECEPTION", "check_in")]),
         furn("RCP.KIOSK1", "CHECKIN_KIOSK", [-2.4, -3.4, -1.95, -3.0], 1.5, "RECEPTION", "Agent 報到機"),
         furn("WAIT.SOFA", "SOFA", [-8.55, -6.55, -6.15, -5.65], 0.8, "WAITING", "等候沙發",
              anchors=[anchor("ANC.WAIT.S1", "ANCHOR_SOFA", (-7.95, -5.8), 90, "WAITING", "sit", cap=1),
                       anchor("ANC.WAIT.S2", "ANCHOR_SOFA", (-6.75, -5.8), 90, "WAITING", "sit", cap=1)]),
         furn("WAIT.TABLE", "COFFEE_TABLE", [-7.9, -5.0, -6.8, -4.5], 0.4, "WAITING", "茶几"),
         furn("WAIT.CHAIR1", "ARMCHAIR", [-5.2, -6.2, -4.4, -5.4], 0.8, "WAITING", "單椅"),
         furn("TMP.DESK1", "DESK", [-8.75, -3.5, -8.05, -2.1], 0.75, "TEMP_WORK", "臨時工作桌 1",
              clear=[("chair_back", [-7.25, -3.5, -6.05, -2.1], 1.2)],
              anchors=[anchor("ANC.TMP.D1", "ANCHOR_DESK", (-7.7, -2.8), 180, "TEMP_WORK", "work", 1.2)]),
         furn("TMP.DESK2", "DESK", [-8.75, -1.95, -8.05, -0.75], 0.75, "TEMP_WORK", "臨時工作桌 2",
              clear=[("chair_back", [-7.25, -1.95, -6.05, -0.75], 1.2)],
              anchors=[anchor("ANC.TMP.D2", "ANCHOR_DESK", (-7.7, -1.35), 180, "TEMP_WORK", "work", 1.2)]),
         furn("TMP.CHAIR1", "CHAIR", [-8.05, -3.1, -7.4, -2.5], 0.9, "TEMP_WORK"),
         furn("TMP.CHAIR2", "CHAIR", [-8.05, -1.65, -7.4, -1.05], 0.9, "TEMP_WORK"),
         furn("PRM.COUNTER", "SERVICE_COUNTER", [7.4, -5.6, 8.75, -2.6], 1.05, "PERMISSION", "授權處理櫃台",
              anchors=[anchor("ANC.PRM.DESK", "ANCHOR_DESK", (6.95, -4.1), 0, "PERMISSION", "permission_wait", 1.0)]),
         furn("PRM.BENCH1", "SOFA", [4.0, -6.55, 6.4, -5.75], 0.8, "PERMISSION", "授權等待座位",
              anchors=[anchor("ANC.PRM.S1", "ANCHOR_SOFA", (4.6, -5.9), 90, "PERMISSION", "permission_wait"),
                       anchor("ANC.PRM.S2", "ANCHOR_SOFA", (5.8, -5.9), 90, "PERMISSION", "permission_wait")]),
         furn("PRM.SCREEN", "DISPLAY", [4.6, 0.95, 8.4, 1.15], 2.6, "PERMISSION", "展示牆螢幕"),
         furn("WC1.FIX", "WC_FIXTURES", [3.4, 5.9, 5.8, 6.75], 0.9, "WC1", "洗手台＋馬桶"),
         furn("WC2.FIX", "WC_FIXTURES", [6.2, 5.9, 8.6, 6.75], 0.9, "WC2", "洗手台＋馬桶"),
         plant("PLT.F1.1", -8.2, -1.2, 0.45, 2.2, "TEMP_WORK", "大型室內觀葉"),
         plant("PLT.F1.2", 2.6, -6.15, 0.55, 3.2, "LOBBY", "琴葉榕"),
         plant("PLT.F1.3", -2.35, -6.15, 0.55, 3.2, "LOBBY", "天堂鳥"),
         plant("PLT.F1.4", 8.15, 0.4, 0.45, 2.5, "PERMISSION", "橄欖樹")]
    C = core_checks("LOBBY") + [
        check("L.MAIN_PATH", "一樓主要通道（入口→電梯廳）", "lobby_main", 3.0, "x", 0.0, (-6.6, 0.4)),
        check("L.MAIN_PATH2", "一樓主要通道（電梯廳段）", "lobby_main", 3.0, "x", 0.0, (0.6, 3.4)),
        check("L.ENTRANCE", "建築主要入口淨寬", "entrance", 2.4, "x", 0.0, (-6.875, -6.875)),
        check("L.CORR_E", "東側公共走廊", "public_corridor", 2.4, "y", 2.6, (3.4, 8.4)),
        check("L.WC1", "公共衛浴 1 入口", "door_bath", 0.9, "x", 4.5, (3.95, 3.95)),
        check("L.WC2", "公共衛浴 2 入口", "door_bath", 0.9, "x", 7.5, (3.95, 3.95))]
    P = [("入口→接待櫃檯", "ENTRY", "ANC.RCP.GUEST1"), ("入口→電梯A", "ENTRY", "ELEVATOR_A_EXIT"), ("入口→電梯B", "ENTRY", "ELEVATOR_B_EXIT"),
         ("入口→樓梯", "ENTRY", "STAIR_EXIT"), ("接待區→授權處理區", "ANC.RCP.GUEST1", "ANC.PRM.DESK"),
         ("等候區→公共衛浴", "ANC.WAIT.S1", "WC1"), ("等候區→公共衛浴2", "ANC.WAIT.S1", "WC2"),
         ("電梯→臨時工作區", "ELEVATOR_A_EXIT", "ANC.TMP.D1")]
    pts = {"ENTRY": [0.0, -6.3]}
    return dict(walls=W, rooms=R, furniture=F, checks=C, paths=P, points=pts,
                terraces=[], canopy=[-3.0, -9.2, 3.0, -7.0])

def wc_block(prefix="", rooms=(("WC", "公共衛浴（無障礙）", 4.4), ("CHANGE", "更衣室", 7.2)), split=5.6):
    W = [wall("P.SVC.S", "partition", [3.2, 3.89, INNER[2], 4.01],
              [door(f"D.{rooms[0][0]}", rooms[0][2], 0.9, swing="-", room_from="CORR_E", room_to=rooms[0][0]),
               door(f"D.{rooms[1][0]}", rooms[1][2], 0.9 if rooms[1][0] != "PANTRY" else 1.4,
                    swing="-" if rooms[1][0] != "PANTRY" else "none", kind="door" if rooms[1][0] != "PANTRY" else "opening",
                    room_from="CORR_E", room_to=rooms[1][0])]),
         wall("P.SVC.MID", "partition", [split - 0.06, 4.01, split + 0.06, INNER[3]])]
    R = [room(rooms[0][0], rooms[0][1], [[3.2, 4.01, split - 0.06, INNER[3]]], "wc"),
         room(rooms[1][0], rooms[1][1], [[split + 0.06, 4.01, INNER[2], INNER[3]]], "service"),
         room("CORR_E", "東側公共走廊", [[3.2, 1.35, INNER[2], 3.89]], "public")]
    return W, R

def layout_rec():
    W = core_walls("REC") + ext_walls(
        front=[window("W.F1", -8.5, 1.5, 0.0, 3.6), door("D.TERRACE", 2.35, 1.6, swing="slide", leaves=2, head=2.6,
                                                         room_from="LOUNGE", room_to="TERRACE"), window("W.F2", 3.4, 8.5, 0.0, 3.6)],
        back=[window("W.B1", 6.0, 8.5, 1.4, 2.6)], left=[window("W.L1", -6.4, -1.0, 0.45, 3.2)],
        right=[window("W.R1", -6.4, -0.6, 0.0, 3.6)])
    w2, r2 = wc_block()
    W += w2 + [
        wall("G.GYM.W", "glass", [3.14, INNER[1], 3.26, -0.34], [door("D.GYM", -1.35, 1.2, swing="+", room_from="LOUNGE", room_to="GYM")]),
        wall("G.GYM.N", "glass", [3.26, -0.46, INNER[2], -0.34])]
    R = common_rooms() + r2 + [
        room("HALL", "公共電梯廳／走廊", [HALL], "public"),
        room("BILLIARD", "撞球區", [[INNER[0], INNER[1], -2.9, -2.3]], "recreation"),
        room("CAFE", "咖啡吧／飲水區", [[INNER[0], -2.3, STAIR_WALL_E[2], -0.69]], "recreation"),
        room("LOUNGE", "沙發休憩／電視／電玩／輕食區", [[-2.9, INNER[1], 3.14, -0.5]], "recreation"),
        room("GYM", "小型健身區", [[3.26, INNER[1], INNER[2], -0.46]], "recreation"),
        room("READING", "閱讀區", [[3.2, -0.34, INNER[2], 1.35]], "recreation")]
    bt = [-5.8 - 1.27, -4.55 - 0.635, -5.8 + 1.27, -4.55 + 0.635]          # 2.54 × 1.27 m (9 ft) table
    F = [furn("BIL.TABLE", "BILLIARD_TABLE", bt, 0.8, "BILLIARD", "撞球桌 2.54×1.27",
              clear=[("cue_zone", [bt[0] - 1.5, bt[1] - 1.5, bt[2] + 1.5, bt[3] + 1.5], 1.5)],
              anchors=[anchor("ANC.BIL.1", "ANCHOR_BILLIARD_TABLE", (-5.8, -2.95), 270, "BILLIARD", "play_billiards", 1.5, 2),
                       anchor("ANC.BIL.2", "ANCHOR_BILLIARD_TABLE", (-5.8, -6.15), 90, "BILLIARD", "play_billiards", 1.5, 2)]),
         furn("CAFE.COUNTER", "COFFEE_COUNTER", [-8.6, -1.29, -5.55, -0.69], 0.95, "CAFE", "咖啡吧台＋飲水機",
              clear=[("queue", [-8.6, -2.3, -5.55, -1.29], 1.0)],
              anchors=[anchor("ANC.CAFE.COFFEE", "ANCHOR_COFFEE_MACHINE", (-7.6, -1.75), 90, "CAFE", "make_coffee", 1.0, 2),
                       anchor("ANC.CAFE.WATER", "ANCHOR_COFFEE_MACHINE", (-6.1, -1.75), 90, "CAFE", "drink_water", 1.0)]),
         furn("LNG.SOFA", "SOFA", [-1.3, -3.4, 1.3, -2.5], 0.8, "LOUNGE", "電視沙發",
              anchors=[anchor("ANC.LNG.S1", "ANCHOR_SOFA", (-0.65, -2.75), 270, "LOUNGE", "watch_tv"),
                       anchor("ANC.LNG.S2", "ANCHOR_SOFA", (0.65, -2.75), 270, "LOUNGE", "play_games")]),
         furn("LNG.TABLE", "COFFEE_TABLE", [-0.6, -4.4, 0.6, -3.9], 0.4, "LOUNGE", "茶几"),
         furn("LNG.TV", "TV_UNIT", [-1.4, INNER[1], 1.4, -6.35], 0.6, "LOUNGE", "電視櫃＋電視＋遊戲主機",
              anchors=[anchor("ANC.LNG.TV", "ANCHOR_TV", (0.0, -6.0), 90, "LOUNGE", "watch_tv"),
                       anchor("ANC.LNG.CONSOLE", "ANCHOR_GAME_CONSOLE", (0.9, -6.0), 90, "LOUNGE", "play_games")]),
         furn("LNG.ARCADE1", "ARCADE", [-2.75, -1.6, -2.05, -0.85], 1.8, "LOUNGE", "街機",
              anchors=[anchor("ANC.ARCADE1", "ANCHOR_GAME_CONSOLE", (-2.4, -2.0), 90, "LOUNGE", "play_arcade", 0.8)]),
         furn("LNG.BISTRO1", "BISTRO_TABLE", [-2.6, -5.5, -1.8, -4.7], 0.75, "LOUNGE", "輕食桌",
              anchors=[anchor("ANC.BISTRO1", "ANCHOR_DINING_TABLE", (-2.2, -4.3), 270, "LOUNGE", "eat", 0.6, 2)]),
         furn("GYM.TREAD", "TREADMILL", [7.75, -6.55, 8.6, -4.55], 1.4, "GYM", "跑步機",
              clear=[("rear_safety", [7.75, -4.55, 8.6, -3.55], 1.0)],
              anchors=[anchor("ANC.GYM.TREAD", "ANCHOR_GYM_EQUIPMENT", (8.17, -5.6), 270, "GYM", "run")]),
         furn("GYM.BIKE", "SPIN_BIKE", [5.9, -6.45, 6.5, -5.25], 1.1, "GYM", "飛輪",
              anchors=[anchor("ANC.GYM.BIKE", "ANCHOR_GYM_EQUIPMENT", (6.2, -5.85), 90, "GYM", "cycle")]),
         furn("GYM.RACK", "DUMBBELL_RACK", [8.15, -2.8, 8.75, -1.3], 0.9, "GYM", "啞鈴架",
              anchors=[anchor("ANC.GYM.WEIGHTS", "ANCHOR_GYM_EQUIPMENT", (7.3, -2.05), 0, "GYM", "lift_weights", 1.2)]),
         furn("GYM.BENCH", "WEIGHT_BENCH", [4.3, -3.2, 5.5, -2.8], 0.45, "GYM", "重量訓練椅"),
         furn("READ.SHELF", "BOOKSHELF", [8.35, -0.3, 8.75, 1.3], 2.0, "READING", "書架（東牆）"),
         furn("READ.CHAIR1", "ARMCHAIR", [5.0, -0.25, 5.8, 0.55], 0.8, "READING", "閱讀椅（面向北側走廊）",
              anchors=[anchor("ANC.READ.1", "ANCHOR_SOFA", (5.4, 0.15), 90, "READING", "read")]),
         furn("READ.TABLE", "SIDE_TABLE", [6.05, -0.15, 6.55, 0.35], 0.5, "READING", "邊桌"),
         furn("READ.CHAIR2", "ARMCHAIR", [6.8, -0.25, 7.6, 0.55], 0.8, "READING", "閱讀椅（面向北側走廊）",
              anchors=[anchor("ANC.READ.2", "ANCHOR_SOFA", (7.2, 0.15), 90, "READING", "read")]),
         furn("WC.FIX", "WC_FIXTURES", [3.4, 5.9, 5.4, 6.75], 0.9, "WC", "洗手台＋馬桶"),
         furn("CHANGE.LOCKER", "LOCKERS", [5.8, 6.25, 8.6, 6.75], 2.0, "CHANGE", "置物櫃＋淋浴"),
         plant("PLT.F2.1", -2.4, -6.25, 0.45, 2.0, "LOUNGE", "龜背芋"),
         plant("PLT.F2.2", 2.65, -3.4, 0.4, 2.2, "LOUNGE", "棕櫚"),
         plant("PLT.F2.3", -4.7, -1.9, 0.35, 0.9, "CAFE", "蕨類")]
    C = core_checks("REC") + [
        check("R.HALL", "公共主走廊（電梯廳前）", "public_corridor", 2.4, "y", 1.0, (-4.8, 2.9)),
        check("R.CORR_E", "東側公共走廊", "public_corridor", 2.4, "y", 2.6, (3.4, 8.4)),
        check("R.GYM_DOOR", "健身區入口", "door_public", 1.2, "y", -1.35, (3.2, 3.2)),
        check("R.BILLIARD_N", "撞球桌周圍操作空間（北）", "billiard", 1.5, "y", -3.2, (-6.9, -4.7)),
        check("R.BILLIARD_E", "撞球桌周圍操作空間（東）", "billiard", 1.5, "x", -4.0, (-5.0, -4.1)),
        check("R.CAFE_QUEUE", "咖啡吧排隊區", "secondary", 1.0, "y", -1.8, (-8.4, -5.8))]
    P = [("電梯→咖啡吧", "ELEVATOR_A_EXIT", "ANC.CAFE.COFFEE"), ("電梯→休憩區", "ELEVATOR_A_EXIT", "ANC.LNG.S1"),
         ("電梯→電玩區", "ELEVATOR_B_EXIT", "ANC.ARCADE1"), ("電梯→撞球區", "ELEVATOR_A_EXIT", "ANC.BIL.1"),
         ("電梯→健身區", "ELEVATOR_B_EXIT", "ANC.GYM.WEIGHTS"), ("電梯→跑步機", "ELEVATOR_B_EXIT", "ANC.GYM.TREAD"),
         ("電梯→公共衛浴", "ELEVATOR_B_EXIT", "WC"), ("電梯→更衣室", "ELEVATOR_B_EXIT", "CHANGE"),
         ("電梯→閱讀區", "ELEVATOR_B_EXIT", "ANC.READ.2"), ("電梯→露台", "ELEVATOR_A_EXIT", "TERRACE"),
         ("樓梯→咖啡吧", "STAIR_EXIT", "ANC.CAFE.WATER")]
    T = [dict(id="TERRACE", name="景觀露台", rect=[-8.6, -9.4, 8.6, OUTER[1]], rail_h=1.1, door="D.TERRACE")]
    R.append(room("TERRACE", "景觀露台", [T[0]["rect"]], "terrace"))
    return dict(walls=W, rooms=R, furniture=F, checks=C, paths=P, points={}, terraces=T)

def layout_office():
    W = core_walls("OFFICE") + ext_walls(
        front=[window("W.F1", -8.5, -4.8, 0.0, 3.0), window("W.F2", -4.4, 6.9, 0.0, 3.0),
               door("D.TERRACE", 7.8, 1.2, swing="slide", head=2.6, room_from="OPEN", room_to="TERRACE")],
        back=[window("W.B1", 6.0, 8.5, 1.2, 2.6)], left=[window("W.L1", -6.4, -3.2, 0.45, 2.9)],
        right=[window("W.R1", -6.4, 0.9, 0.0, 3.0)])
    w2, r2 = wc_block(rooms=(("WC", "公共衛浴（無障礙）", 4.4), ("PANTRY", "茶水間", 7.2)))
    W += w2 + [
        wall("G.MEET.E", "glass", [-4.66, INNER[1], -4.54, -2.54], [door("D.MEET", -3.3, 1.0, swing="+", room_from="OPEN", room_to="MEETING")]),
        wall("P.MEET.N", "partition", [INNER[0], -2.66, -4.54, -2.54]),
        wall("P.FOCUS.E", "partition", [STAIR_WALL_E[2] - 0.12, -2.54, STAIR_WALL_E[2], -0.69],
             [door("D.FOCUS", -1.6, 0.9, swing="+", room_from="OPEN", room_to="FOCUS")])]
    R = common_rooms() + r2 + [
        room("HALL", "公共電梯廳／主走廊", [HALL], "public"),
        room("MEETING", "玻璃會議室（6人）", [[INNER[0], INNER[1], -4.66, -2.66]], "meeting"),
        room("FOCUS", "專注工作室", [[INNER[0], -2.54, STAIR_WALL_E[2] - 0.12, -0.69]], "focus"),
        room("OPEN", "開放辦公區（6 組員座位＋2 訪客座位）", [[-4.54, INNER[1], INNER[2], -0.5]], "office"),
        room("COLLAB", "小型開放協作區", [[3.2, -0.5, INNER[2], 1.35]], "office"),
        room("LOUNGE", "休憩區", [[-3.2, INNER[1], -0.4, -4.4]], "office")]
    F = []
    def desk(id, x0, y0, face, kind, label):
        """1.4 × 0.7 desk; face = +1 (user sits on +y side, faces −y) or −1. Chair zone 0.8, behind-chair aisle 1.2."""
        rect = [x0, y0, x0 + 1.4, y0 + 0.7]
        cy0, cy1 = (y0 + 0.7, y0 + 1.5) if face > 0 else (y0 - 0.8, y0)
        back = [x0, cy1, x0 + 1.4, cy1 + 1.2] if face > 0 else [x0, cy0 - 1.2, x0 + 1.4, cy0]
        F.append(furn(id, "DESK", rect, 0.75, "OPEN", label, clear=[("chair_back", back, 1.2)],
                      anchors=[anchor(f"ANC.{id}", "ANCHOR_DESK", (x0 + 0.7, (cy0 + cy1)/2), 270 if face > 0 else 90, "OPEN", kind, 1.2),
                               anchor(f"ANC.{id}.STAND", "ANCHOR_CHAIR", (x0 + 0.7, cy1 + 0.35 if face > 0 else cy0 - 0.35),
                                      270 if face > 0 else 90, "OPEN", "stand_up", 0.6)]))
        F.append(furn(id + ".CHAIR", "CHAIR", [x0 + 0.4, cy0 + 0.1, x0 + 1.0, cy1 - 0.1], 0.95, "OPEN", "辦公椅"))
    # team bench: 2 rows × 3 desks back to back (x 1.5…5.7); north row users face south
    for i in range(3):
        desk(f"DSK.N{i + 1}", 1.5 + 1.4*i, -3.4, +1, "lead_work" if i == 0 else "agent_work", "組長座位" if i == 0 else "組員座位")
        desk(f"DSK.S{i + 1}", 1.5 + 1.4*i, -4.1, -1, "lead_work" if i == 0 else "agent_work", "組長座位" if i == 0 else "組員座位")
    for i in range(2):
        desk(f"DSK.V{i + 1}", -2.9 + 1.4*i, -3.4, +1, "visitor_work", "跨專案訪客座位")
    F += [furn("MEET.TABLE", "MEETING_TABLE", [-7.7, -5.2, -5.7, -4.2], 0.75, "MEETING", "6 人會議桌",
               clear=[("chairs", [-7.7, -5.95, -5.7, -3.45], 0.0)],
               anchors=[anchor(f"ANC.MEET.{i}", "ANCHOR_CHAIR", (-7.35 + 0.65*(i % 3), -5.6 if i < 3 else -3.8), 90 if i < 3 else 270,
                               "MEETING", "meeting") for i in range(6)]),
          furn("MEET.SCREEN", "DISPLAY", [-8.75, -5.4, -8.6, -4.0], 1.6, "MEETING", "會議螢幕"),
          furn("FOCUS.DESK", "DESK", [INNER[0], -2.4, -7.35, -1.7], 0.75, "FOCUS", "專注工作桌",
               anchors=[anchor("ANC.FOCUS", "ANCHOR_DESK", (-7.0, -2.05), 180, "FOCUS", "focus_work", 1.0)]),
          furn("LNG.SOFA", "SOFA", [-2.9, -6.6, -0.7, -5.75], 0.8, "LOUNGE", "休憩沙發",
               anchors=[anchor("ANC.LNG.1", "ANCHOR_SOFA", (-2.3, -5.9), 90, "LOUNGE", "rest"),
                        anchor("ANC.LNG.2", "ANCHOR_SOFA", (-1.3, -5.9), 90, "LOUNGE", "rest")]),
          furn("LNG.TABLE", "COFFEE_TABLE", [-2.3, -5.2, -1.3, -4.75], 0.4, "LOUNGE", "茶几"),
          furn("COL.TABLE", "HIGH_TABLE", [5.0, 0.0, 7.0, 0.8], 1.05, "COLLAB", "協作高桌＋白板",
               anchors=[anchor("ANC.COL.1", "ANCHOR_DESK", (6.0, -0.3), 90, "COLLAB", "collaborate", 0.8, 4)]),
          furn("COL.BOARD", "WHITEBOARD", [3.4, -0.45, 4.6, -0.35], 1.9, "COLLAB", "白板"),
          furn("PANTRY.COUNTER", "KITCHEN_COUNTER", [5.8, 6.15, 8.75, 6.75], 0.9, "PANTRY", "茶水間流理台",
               clear=[("work_aisle", [5.8, 4.95, 8.75, 6.15], 1.2)],
               anchors=[anchor("ANC.PANTRY", "ANCHOR_COFFEE_MACHINE", (7.0, 5.6), 90, "PANTRY", "make_coffee", 1.0, 2)]),
          furn("WC.FIX", "WC_FIXTURES", [3.4, 5.9, 5.4, 6.75], 0.9, "WC", "洗手台＋馬桶"),
          furn("PRINT", "PRINTER", [7.9, -1.7, 8.75, -0.9], 1.1, "OPEN", "事務機"),
          plant("PLT.OF.1", -4.0, -6.25, 0.3, 1.2, "OPEN", "虎尾蘭"),
          plant("PLT.OF.2", 6.4, -6.3, 0.4, 1.8, "OPEN", "橡膠樹"),
          plant("PLT.OF.3", -0.35, -6.35, 0.3, 1.4, "LOUNGE", "金錢樹")]
    C = core_checks("OFFICE") + [
        check("O.HALL", "公共主走廊（電梯廳前）", "public_corridor", 2.4, "y", 1.0, (-4.8, 2.9)),
        check("O.CORR_E", "東側公共走廊", "public_corridor", 2.4, "y", 2.6, (3.4, 8.4)),
        check("O.AISLE_W", "會議室前次要走道", "secondary", 1.5, "x", -3.9, (-3.35, -2.75)),
        check("O.AISLE_V", "訪客座位與團隊座位間次要走道", "secondary", 1.5, "x", 0.7, (-3.35, -2.75)),
        check("O.AISLE_E", "團隊座位東側次要走道", "secondary", 1.5, "x", 6.5, (-4.05, -2.75)),
        check("O.CHAIR_N", "辦公椅後方通行（北列）", "chair_back", 1.2, "y", -1.3, (1.6, 5.6)),
        check("O.CHAIR_S", "辦公椅後方通行（南列）", "chair_back", 1.2, "y", -5.5, (1.6, 5.6)),
        check("O.MEET_DOOR", "會議室入口", "door_meeting", 1.0, "y", -3.3, (-4.6, -4.6)),
        check("O.FOCUS_DOOR", "專注室入口", "door_meeting", 0.9, "y", -1.6, (-5.21, -5.21)),
        check("O.WC_DOOR", "衛浴入口", "door_bath", 0.9, "x", 4.4, (3.95, 3.95)),
        check("O.PANTRY", "茶水間操作通道", "kitchen", 1.2, "y", 5.5, (6.0, 8.5))]
    seats = [f"ANC.DSK.{r}{i}" for r in "NS" for i in (1, 2, 3)] + ["ANC.DSK.V1", "ANC.DSK.V2"]
    P = [(f"電梯→{s[4:]}", "ELEVATOR_A_EXIT", s) for s in seats]
    for s in seats:
        P += [(f"{s[4:]}→會議室", s, "ANC.MEET.0"), (f"{s[4:]}→專注室", s, "ANC.FOCUS"), (f"{s[4:]}→茶水間", s, "ANC.PANTRY"),
              (f"{s[4:]}→衛浴", s, "WC"), (f"{s[4:]}→露台", s, "TERRACE"), (f"{s[4:]}→樓梯", s, "STAIR_EXIT")]
    P += [("電梯B→協作區", "ELEVATOR_B_EXIT", "ANC.COL.1"), ("電梯→休憩區", "ELEVATOR_B_EXIT", "ANC.LNG.1")]
    T = [dict(id="TERRACE", name="景觀露台", rect=[2.0, -9.4, 8.6, OUTER[1]], rail_h=1.1, door="D.TERRACE")]
    R.append(room("TERRACE", "景觀露台", [T[0]["rect"]], "terrace"))
    return dict(walls=W, rooms=R, furniture=F, checks=C, paths=P, points={}, terraces=T,
                desks=dict(lead=["DSK.N1", "DSK.S1"], agent=["DSK.N2", "DSK.N3", "DSK.S2", "DSK.S3"], visitor=["DSK.V1", "DSK.V2"]))

# --- residential: two 20-ping one-bedroom units — unit type follows the user's reference plan (2026-12-03, D-16):
#     玄關（鞋櫃）→ 衛浴緊鄰玄關；臥室以玻璃拉門與客廳分隔，臥室旁開放式琴房／書桌區（靠窗）；
#     客廳 2.2 m 沙發；開放式廚房（中島水槽＋冰箱＋爐台）；陽台由廚房／餐區出入（含洗衣機）。
A_BOX = [INNER[0], INNER[1], 3.1, -0.6]
B_X0 = 3.3
A_BAND = (-3.62, -3.50)          # unit A: front (façade) band = bedroom + study, north band = bath / porch / living / kitchen
B_BAND = (0.85, 0.97)            # unit B: north wing = bath + study + bedroom, south = porch / living / kitchen
def layout_res():
    W = core_walls("RES") + ext_walls(
        front=[window("W.A.BED", -8.5, -7.4, 0.9, 2.6), window("W.A.BED3", -5.5, -3.9, 0.9, 2.6), window("W.A.STUDY", -1.6, -0.3, 0.9, 2.6),
               door("D.A.TERRACE", 2.0, 1.6, swing="slide", leaves=2, head=2.6, room_from="A.DINING", room_to="A.TERRACE"),
               window("W.B.KIT", 4.4, 8.4, 1.0, 2.6)],
        back=[window("W.B.BED", 3.6, 8.4, 0.9, 2.6)],
        left=[window("W.A.BED2", -6.5, -5.1, 0.9, 2.6), window("W.A.BATH", -2.6, -1.6, 1.6, 2.4)],
        right=[window("W.B.KIT2", -6.4, -5.8, 0.9, 2.6), door("D.B.TERRACE", -4.6, 1.6, swing="slide", leaves=2, head=2.6,
                                                              room_from="B.KITCHEN", room_to="B.TERRACE"),
               window("W.B.LIV2", -3.0, -0.6, 0.0, 2.9), window("W.B.STUDY", 1.3, 3.3, 0.9, 2.6), window("W.B.BED2", 4.2, 6.2, 0.9, 2.6)])
    W += [wall("DM.HALL.S", "demise", [STAIR_WALL_E[2], -0.6, 3.1, -0.4],
               [door("D.A.ENTRY", -4.55, 1.0, swing="-", hinge="a", room_from="HALL", room_to="A.ENTRY")]),
          wall("DM.AB", "demise", [3.1, INNER[1], 3.3, 3.55],
               [door("D.B.ENTRY", 0.3, 1.0, swing="+", hinge="b", room_from="HALL", room_to="B.ENTRY")]),
          # unit A
          wall("A.P.BATH.E", "partition", [-6.2, A_BAND[1], -6.08, -0.69], [door("D.A.BATH", -2.0, 0.9, swing="-", room_from="A.ENTRY", room_to="A.BATH")]),
          wall("A.P.BATH.S", "partition", [INNER[0], A_BAND[0], -6.2, A_BAND[1]]),
          wall("A.G.BED", "glass", [-6.2, A_BAND[0], 0.0, A_BAND[1]],
               [door("D.A.BED", -3.0, 1.0, swing="slide", head=2.4, room_from="A.LIVING", room_to="A.BED")]),
          wall("A.P.DINING.W", "partition", [0.0, INNER[1], 0.12, A_BAND[1]]),
          wall("A.G.SHOWER", "glass", [-7.55, -1.89, -7.47, -0.69], h=2.1),
          # unit B
          wall("B.P.BATH.S", "partition", [B_X0, B_BAND[0], 5.6, B_BAND[1]], [door("D.B.BATH", 4.9, 0.9, swing="+", room_from="B.ENTRY", room_to="B.BATH")]),
          wall("B.G.BED", "glass", [5.6, B_BAND[0], INNER[2], B_BAND[1]],
               [door("D.B.BED", 7.0, 1.0, swing="slide", head=2.4, room_from="B.LIVING", room_to="B.STUDY")]),
          wall("B.P.BATH.E", "partition", [5.6, B_BAND[1], 5.72, 3.65]),
          wall("B.P.BED.S", "partition", [3.2, 3.53, 5.6, 3.65]),
          wall("B.G.SHOWER", "glass", [4.5, 2.29, 4.58, 3.53], h=2.1)]
    R = common_rooms() + [
        room("HALL", "住宅公共走廊／電梯廳", [[STAIR_WALL_E[2], -0.4, 3.1, 3.55]], "public"),
        room("A.ENTRY", "A戶 玄關＋鞋櫃", [[-6.08, A_BAND[1], -4.0, -0.69], [STAIR_WALL_E[2], -0.69, -4.0, -0.6]], "residence", "A"),
        room("A.BATH", "A戶 衛浴（淋浴）", [[INNER[0], A_BAND[1], -6.2, -0.69]], "residence", "A", 2.0),
        room("A.LIVING", "A戶 客廳", [[-4.0, A_BAND[1], -0.4, -0.6]], "residence", "A", 3.0),
        room("A.KITCHEN", "A戶 開放式廚房（中島）", [[-0.4, A_BAND[1], 3.1, -0.6]], "residence", "A", 3.0),
        room("A.DINING", "A戶 餐區＋陽台出入", [[0.12, INNER[1], 3.1, A_BAND[1]]], "residence", "A", 2.5),
        room("A.BED", "A戶 主臥室", [[INNER[0], INNER[1], -3.6, A_BAND[0]]], "residence", "A", 4.5),
        room("A.STUDY", "A戶 琴房／書桌區（與臥室相通）", [[-3.6, INNER[1], 0.0, A_BAND[0]]], "residence", "A", 3.0),
        room("B.ENTRY", "B戶 玄關＋鞋櫃", [[B_X0, -0.6, 5.0, B_BAND[0]]], "residence", "B"),
        room("B.LIVING", "B戶 客廳", [[5.0, -0.6, INNER[2], B_BAND[0]], [B_X0, -3.4, INNER[2], -0.6]], "residence", "B", 5.0),
        room("B.KITCHEN", "B戶 開放式廚房（中島）＋餐區", [[B_X0, INNER[1], INNER[2], -3.4]], "residence", "B", 4.5),
        room("B.BATH", "B戶 衛浴（淋浴）", [[B_X0, B_BAND[1], 5.6, 3.53]], "residence", "B", 2.0),
        room("B.STUDY", "B戶 琴房／書桌區（與臥室相通）", [[5.72, B_BAND[1], INNER[2], 3.65]], "residence", "B", 2.5),
        room("B.BED", "B戶 主臥室", [[3.2, 3.65, INNER[2], INNER[3]]], "residence", "B", 5.0)]
    F = [
        # ---- unit A
        furn("A.SHOE", "SHOE_CABINET", [-6.08, -1.1, -5.2, -0.69], 1.1, "A.ENTRY", "鞋櫃（入門右手）"),
        furn("A.BATH.SHOWER", "SHOWER", [INNER[0], -1.89, -7.55, -0.69], 0.05, "A.BATH", "淋浴間", collide=False),
        furn("A.BATH.WC", "TOILET", [-7.25, -1.39, -6.85, -0.69], 0.8, "A.BATH", "馬桶"),
        furn("A.BATH.VANITY", "VANITY", [-7.9, A_BAND[1], -6.7, -2.95], 0.85, "A.BATH", "洗手台＋鏡櫃"),
        furn("A.BED.WARD", "WARDROBE", [INNER[0], -4.9, -8.15, -3.7], 2.2, "A.BED", "衣櫃"),
        furn("A.BED.BED", "BED_DOUBLE", [-7.3, INNER[1], -5.7, -4.75], 0.55, "A.BED", "雙人床 1.6×2.0",
             clear=[("bed_side_W", [-8.15, INNER[1], -7.3, -4.95], 0.8), ("bed_side_E", [-5.7, -6.3, -4.8, -4.75], 0.8),
                    ("bed_end", [-7.3, -4.75, -5.7, -3.75], 1.0)],
             anchors=[anchor("ANC.A.BED", "ANCHOR_BED", (-6.5, -5.75), 90, "A.BED", "sleep", 0.8, 1)]),
        furn("A.BED.NS1", "NIGHTSTAND", [-5.7, INNER[1], -5.25, -6.3], 0.5, "A.BED", "床頭櫃"),
        furn("A.STU.PIANO", "PIANO_UPRIGHT", [-3.3, INNER[1], -1.8, -6.15], 1.25, "A.STUDY", "直立式鋼琴",
             anchors=[anchor("ANC.A.PIANO", "ANCHOR_CHAIR", (-2.55, -5.75), 270, "A.STUDY", "play", 0.6, 1)]),
        furn("A.STU.DESK", "DESK", [-0.6, -6.4, 0.0, -4.6], 0.75, "A.STUDY", "雙人書桌（靠窗）",
             clear=[("chairs", [-1.4, -6.4, -0.6, -4.6], 0.8)],
             anchors=[anchor("ANC.A.STUDY", "ANCHOR_DESK", (-1.0, -5.5), 0, "A.STUDY", "work", 0.6, 2)]),
        furn("A.LIV.SOFA", "SOFA", [-3.4, -1.45, -1.2, -0.6], 0.8, "A.LIVING", "沙發 2.2×0.8",
             anchors=[anchor("ANC.A.SOFA", "ANCHOR_SOFA", (-2.3, -1.0), 270, "A.LIVING", "sit", 0.6, 3)]),
        furn("A.LIV.TABLE", "COFFEE_TABLE", [-2.8, -2.25, -1.8, -1.85], 0.4, "A.LIVING", "茶几＋地毯"),
        furn("A.KIT.FRIDGE", "FRIDGE", [-0.4, -1.3, 0.4, -0.6], 1.9, "A.KITCHEN", "冰箱"),
        furn("A.KIT.COUNTER", "KITCHEN_COUNTER", [0.4, -1.2, 3.1, -0.6], 0.9, "A.KITCHEN", "流理台＋爐台",
             clear=[("work_aisle", [0.9, -2.45, 2.5, -1.2], 1.2)]),
        furn("A.KIT.ISLAND", "KITCHEN_ISLAND", [0.9, -3.05, 2.5, -2.45], 0.9, "A.KITCHEN", "中島（水槽）"),
        furn("A.DIN.TABLE", "DINING_TABLE", [0.3, -5.3, 1.1, -4.1], 0.75, "A.DINING", "餐桌",
             anchors=[anchor("ANC.A.DINE", "ANCHOR_DINING_TABLE", (1.45, -4.7), 180, "A.DINING", "eat", 0.6, 2)]),
        plant("PLT.A.1", 2.7, -3.9, 0.3, 1.6, "A.DINING", "小型橄欖樹"),
        # ---- unit B
        furn("B.SHOE", "SHOE_CABINET", [B_X0, -1.5, 3.7, -0.3], 1.1, "B.ENTRY", "鞋櫃（入門右手）"),
        furn("B.BATH.SHOWER", "SHOWER", [B_X0, 2.33, 4.5, 3.53], 0.05, "B.BATH", "淋浴間", collide=False),
        furn("B.BATH.WC", "TOILET", [5.0, 2.83, 5.4, 3.53], 0.8, "B.BATH", "馬桶"),
        furn("B.BATH.VANITY", "VANITY", [B_X0, 1.0, 3.85, 2.1], 0.85, "B.BATH", "洗手台＋鏡櫃"),
        furn("B.STU.PIANO", "PIANO_UPRIGHT", [5.72, 1.9, 6.32, 3.4], 1.25, "B.STUDY", "直立式鋼琴",
             anchors=[anchor("ANC.B.PIANO", "ANCHOR_CHAIR", (6.7, 2.65), 180, "B.STUDY", "play", 0.6, 1)]),
        furn("B.STU.DESK", "DESK", [8.2, 1.3, INNER[2], 3.1], 0.75, "B.STUDY", "雙人書桌（靠窗）",
             clear=[("chairs", [7.65, 1.3, 8.2, 3.1], 0.55)],
             anchors=[anchor("ANC.B.STUDY", "ANCHOR_DESK", (7.75, 2.2), 0, "B.STUDY", "work", 0.6, 2)]),
        furn("B.BED.BED", "BED_DOUBLE", [5.2, 4.75, 6.8, INNER[3]], 0.55, "B.BED", "雙人床 1.6×2.0",
             clear=[("bed_side_W", [3.8, 4.75, 5.2, 6.3], 0.8), ("bed_side_E", [6.8, 4.75, 8.25, 6.3], 0.8),
                    ("bed_end", [5.2, 3.65, 6.8, 4.75], 1.0)],
             anchors=[anchor("ANC.B.BED", "ANCHOR_BED", (6.0, 5.75), 270, "B.BED", "sleep", 0.8, 1)]),
        furn("B.BED.NS1", "NIGHTSTAND", [4.75, 6.3, 5.2, INNER[3]], 0.5, "B.BED", "床頭櫃"),
        furn("B.BED.NS2", "NIGHTSTAND", [6.8, 6.3, 7.25, INNER[3]], 0.5, "B.BED", "床頭櫃"),
        furn("B.BED.WARD", "WARDROBE", [3.2, 4.0, 3.8, 6.6], 2.2, "B.BED", "衣櫃"),
        furn("B.LIV.SOFA", "SOFA", [B_X0, -3.2, 4.15, -1.0], 0.8, "B.LIVING", "沙發 2.2×0.8",
             anchors=[anchor("ANC.B.SOFA", "ANCHOR_SOFA", (3.75, -2.1), 0, "B.LIVING", "sit", 0.6, 3)]),
        furn("B.LIV.TABLE", "COFFEE_TABLE", [4.55, -2.6, 5.05, -1.6], 0.4, "B.LIVING", "茶几＋地毯"),
        furn("B.KIT.COUNTER", "KITCHEN_COUNTER", [B_X0, INNER[1], 3.9, -4.4], 0.9, "B.KITCHEN", "流理台＋爐台",
             clear=[("work_aisle", [4.0, -6.0, 5.2, -4.4], 1.2)]),
        furn("B.KIT.FRIDGE", "FRIDGE", [B_X0, -4.3, 4.0, -3.6], 1.9, "B.KITCHEN", "冰箱"),
        furn("B.KIT.ISLAND", "KITCHEN_ISLAND", [5.2, -6.0, 5.8, -4.4], 0.9, "B.KITCHEN", "中島（水槽）"),
        furn("B.KIT.TABLE", "DINING_TABLE", [6.8, -6.4, 8.0, -5.6], 0.75, "B.KITCHEN", "餐桌",
             anchors=[anchor("ANC.B.DINE", "ANCHOR_DINING_TABLE", (7.4, -5.25), 270, "B.KITCHEN", "eat", 0.6, 2)]),
        plant("PLT.B.1", 8.3, -0.2, 0.3, 1.6, "B.LIVING", "室內觀葉植物")]
    T = [dict(id="A.TERRACE", name="A戶 私人大露台", rect=[-5.2, -9.4, 3.0, OUTER[1]], rail_h=1.1, door="D.A.TERRACE", unit="A"),
         dict(id="B.TERRACE", name="B戶 私人大露台", rect=[OUTER[2], -6.6, 11.4, 1.7], rail_h=1.1, door="D.B.TERRACE", unit="B")]
    for t in T: R.append(room(t["id"], t["name"], [t["rect"]], "terrace", t["unit"], 6.0))
    F += [furn("A.TER.CHAIRS", "OUTDOOR_SET", [-5.05, -9.2, -3.75, -7.3], 0.75, "A.TERRACE", "戶外座椅＋茶几",
               anchors=[anchor("ANC.A.TERRACE", "ANCHOR_SOFA", (-3.4, -8.25), 180, "A.TERRACE", "rest")]),
          furn("A.TER.WASHER", "WASHER", [2.15, -9.3, 2.85, -8.6], 0.9, "A.TERRACE", "洗衣機"),
          plant("PLT.A.T1", 0.5, -9.0, 0.3, 1.2, "A.TERRACE", "露台灌木"),
          furn("B.TER.CHAIRS", "OUTDOOR_SET", [9.3, 0.15, 10.9, 1.5], 0.75, "B.TERRACE", "戶外座椅＋茶几",
               anchors=[anchor("ANC.B.TERRACE", "ANCHOR_SOFA", (10.1, -0.2), 90, "B.TERRACE", "rest")]),
          furn("B.TER.WASHER", "WASHER", [10.6, -6.5, 11.3, -5.8], 0.9, "B.TERRACE", "洗衣機"),
          plant("PLT.B.T1", 10.9, -3.3, 0.35, 1.2, "B.TERRACE", "露台灌木")]
    C = core_checks("RES") + [
        check("H.HALL", "住宅公共走廊（電梯廳前）", "res_corridor", 2.4, "y", 1.0, (-4.9, 2.9)),
        check("H.A_DOOR", "A戶住宅入口", "door_res", 1.0, "x", -4.55, (-0.5, -0.5)),
        check("H.B_DOOR", "B戶住宅入口", "door_res", 1.0, "y", 0.3, (3.2, 3.2)),
        check("H.B_DOOR_APPROACH", "B戶入口前走廊側淨寬", "door_res", 1.0, "y", 0.3, (2.4, 3.0)),
        check("A.PATH", "A戶主要室內通道（玄關→客廳→廚房）", "res_main", 1.2, "y", -2.8, (-3.4, -1.2)),
        check("A.BATH_DOOR", "A戶衛浴入口", "door_bath", 0.9, "y", -2.0, (-6.14, -6.14)),
        check("A.BATH_APPROACH", "A戶衛浴門前（玄關側）淨寬", "door_bath", 0.9, "y", -2.0, (-5.95, -5.75)),
        check("A.BED_DOOR", "A戶臥室玻璃拉門", "door_bath", 0.9, "x", -3.0, (-3.56, -3.56)),
        check("A.BED_SIDE_W", "A戶床側通行（西，衣櫃前）", "bed_side", 0.8, "x", -7.75, (-6.6, -5.0)),
        check("A.BED_SIDE_E", "A戶床側通行（東）", "bed_side", 0.8, "x", -5.0, (-6.2, -4.9)),
        check("A.BED_END", "A戶床尾通行", "bed_end", 1.0, "y", -4.2, (-7.2, -5.8)),
        check("A.KITCHEN", "A戶廚房操作通道（流理台與中島之間）", "kitchen", 1.2, "y", -1.8, (1.0, 2.4)),
        check("A.DINING", "A戶餐區→陽台通道", "res_main", 1.2, "x", 2.0, (-6.0, -4.0)),
        check("B.PATH", "B戶主要室內通道（玄關→客廳）", "res_main", 1.2, "y", -0.2, (4.3, 5.0)),
        check("B.BATH_DOOR", "B戶衛浴入口", "door_bath", 0.9, "x", 4.9, (0.91, 0.91)),
        check("B.BED_DOOR", "B戶臥室玻璃拉門", "door_bath", 0.9, "x", 7.0, (0.91, 0.91)),
        check("B.STUDY", "B戶琴房通道（鋼琴與書桌之間）", "res_main", 1.2, "x", 7.0, (1.9, 3.1)),
        check("B.BED_SIDE_W", "B戶床側通行（西）", "bed_side", 0.8, "x", 4.5, (4.9, 6.2)),
        check("B.BED_SIDE_E", "B戶床側通行（東）", "bed_side", 0.8, "x", 7.5, (4.9, 6.2)),
        check("B.BED_END", "B戶床尾通行", "bed_end", 1.0, "y", 4.2, (5.3, 6.7)),
        check("B.KITCHEN", "B戶廚房操作通道（流理台與中島之間）", "kitchen", 1.2, "x", 4.5, (-6.0, -4.5)),
        check("A.TERRACE", "A戶露台通行", "terrace", 1.2, "y", -8.2, (-3.4, 1.8)),
        check("B.TERRACE", "B戶露台通行", "terrace", 1.2, "x", 10.2, (-5.6, -0.6))]
    P = [("電梯→A戶", "ELEVATOR_A_EXIT", "A.ENTRY"), ("電梯→B戶", "ELEVATOR_B_EXIT", "B.ENTRY"),
         ("樓梯→A戶", "STAIR_EXIT", "A.ENTRY"), ("樓梯→B戶", "STAIR_EXIT", "B.ENTRY"),
         ("A 玄關→衛浴", "A.ENTRY", "A.BATH"), ("A 玄關→客廳", "A.ENTRY", "A.LIVING"), ("A 客廳→臥室", "A.LIVING", "A.BED"),
         ("A 臥室→琴房", "A.BED", "A.STUDY"), ("A 臥室→衛浴", "A.BED", "A.BATH"), ("A 客廳→廚房", "A.LIVING", "A.KITCHEN"),
         ("A 廚房→餐區", "A.KITCHEN", "A.DINING"), ("A 餐區→陽台", "A.DINING", "A.TERRACE"),
         ("A 客廳→床邊", "A.LIVING", "ANC.A.BED"), ("A 玄關→沙發", "A.ENTRY", "ANC.A.SOFA"), ("A 客廳→書桌", "A.LIVING", "ANC.A.STUDY"),
         ("A 客廳→鋼琴", "A.LIVING", "ANC.A.PIANO"), ("A 廚房→餐桌", "A.KITCHEN", "ANC.A.DINE"), ("A 露台→戶外座椅", "A.DINING", "ANC.A.TERRACE"),
         ("A 住宅→公共走廊", "A.ENTRY", "HALL"),
         ("B 玄關→衛浴", "B.ENTRY", "B.BATH"), ("B 玄關→客廳", "B.ENTRY", "B.LIVING"), ("B 客廳→琴房", "B.LIVING", "B.STUDY"),
         ("B 客廳→臥室", "B.LIVING", "B.BED"), ("B 臥室→衛浴", "B.BED", "B.BATH"), ("B 客廳→廚房", "B.LIVING", "B.KITCHEN"),
         ("B 廚房→陽台", "B.KITCHEN", "B.TERRACE"), ("B 客廳→床邊", "B.LIVING", "ANC.B.BED"), ("B 玄關→沙發", "B.ENTRY", "ANC.B.SOFA"),
         ("B 客廳→書桌", "B.LIVING", "ANC.B.STUDY"), ("B 客廳→鋼琴", "B.LIVING", "ANC.B.PIANO"), ("B 廚房→餐桌", "B.KITCHEN", "ANC.B.DINE"),
         ("B 露台→戶外座椅", "B.KITCHEN", "ANC.B.TERRACE"), ("B 住宅→公共走廊", "B.ENTRY", "HALL")]
    # negative tests: the two units / terraces must NOT connect except through the public hall
    N = [("A 露台↛B 露台", "ANC.A.TERRACE", "ANC.B.TERRACE", "units_separate")]
    return dict(walls=W, rooms=R, furniture=F, checks=C, paths=P, points={}, terraces=T, negative_paths=N)

def layout_roof():
    PH = FLOOR_TYPES["ROOF"]["h"]
    W = core_walls("ROOF") + [
        wall("EXT.LEFT", "ext", [OUTER[0], STAIR_WALL_S[1], OUTER[0] + EXT_T, OUTER[3] - EXT_T], group="WALL_EXTERIOR_LEFT"),
        wall("EXT.BACK", "ext", [OUTER[0], OUTER[3] - EXT_T, 3.2, OUTER[3]], group="WALL_EXTERIOR_BACK"),
        wall("PH.S", "glass", [STAIR_WALL_E[2], -0.6, 3.1, -0.4], [door("D.PH.S", 0.0, 1.6, swing="slide", leaves=2, head=2.6,
                                                                         room_from="HALL", room_to="RING")]),
        wall("PH.E", "glass", [3.1, -0.6, 3.3, 3.55], [door("D.PH.E", 1.4, 1.2, swing="slide", head=2.6, room_from="HALL", room_to="EAST_GARDEN")])]
    # perimeter guard: 0.3 m parapet + glass to 1.2 m (open roof outside the penthouse)
    for (i, r) in enumerate(([OUTER[0], OUTER[1], OUTER[2], OUTER[1] + 0.15], [OUTER[2] - 0.15, OUTER[1], OUTER[2], OUTER[3]],
                             [3.2, OUTER[3] - 0.15, OUTER[2], OUTER[3]], [OUTER[0], OUTER[1], OUTER[0] + 0.15, STAIR_WALL_S[1]])):
        W.append(wall(f"RAIL.{i}", "rail", r, h=1.2, group="ARCH_BALCONIES"))
    R = common_rooms() + [
        room("HALL", "屋頂電梯廳（玻璃梯廳）", [[STAIR_WALL_E[2], -0.4, 3.1, 3.55]], "public"),
        room("RING", "環狀散步步道", [[-8.6, -6.6, 8.6, -4.8], [-8.6, -2.6, 8.6, -0.8], [-8.6, -4.8, -6.8, -2.6], [6.8, -4.8, 8.6, -2.6]], "garden"),
        room("ISLAND", "中央景觀島（花台＋水景）", [[-6.8, -4.8, 6.8, -2.6]], "garden"),
        room("EAST_GARDEN", "東側花園＋涼亭", [[3.3, -0.8, 8.85, 6.85]], "garden")]
    F = [furn("RF.PLANTER.W", "PLANTER", [-6.6, -4.6, -1.5, -3.1], 0.45, "ISLAND", "景觀花台（灌木＋觀賞草＋花卉）"),
         furn("RF.POOL", "WATER_FEATURE", [-1.3, -4.4, 1.3, -3.0], 0.4, "ISLAND", "小型水景"),
         furn("RF.PLANTER.E", "PLANTER", [1.5, -4.6, 6.6, -3.1], 0.45, "ISLAND", "景觀花台（灌木＋觀賞草＋花卉）"),
         plant("RF.TREE1", -4.0, -3.7, 0.6, 4.0, "ISLAND", "景觀樹", "planter"),
         plant("RF.TREE2", 4.0, -3.7, 0.6, 4.0, "ISLAND", "景觀樹", "planter"),
         furn("RF.BENCH1", "BENCH", [-6.2, -3.05, -4.4, -2.65], 0.45, "ISLAND", "戶外長椅（景觀島北緣，面向步道）",
              anchors=[anchor("ANC.RF.BENCH1", "ANCHOR_SOFA", (-5.3, -2.35), 90, "RING", "rest", 0.6, 2)]),
         furn("RF.BENCH2", "BENCH", [4.4, -3.05, 6.2, -2.65], 0.45, "ISLAND", "戶外長椅（景觀島北緣，面向步道）",
              anchors=[anchor("ANC.RF.BENCH2", "ANCHOR_SOFA", (5.3, -2.35), 90, "RING", "rest", 0.6, 2)]),
         furn("RF.PAV.POSTS", "PAVILION_POSTS", [4.6, 2.6, 8.4, 6.4], 3.0, "EAST_GARDEN", "景觀涼亭（四角柱，柱位不在步道上）", collide=False),
         furn("RF.PAV.SOFA", "OUTDOOR_SET", [5.4, 4.8, 7.6, 5.8], 0.75, "EAST_GARDEN", "涼亭座位",
              anchors=[anchor("ANC.RF.PAVILION", "ANCHOR_SOFA", (6.5, 4.4), 90, "EAST_GARDEN", "rest", 0.8, 4)]),
         furn("RF.BED.E1", "PLANTER", [3.4, 2.6, 4.3, 6.6], 0.45, "EAST_GARDEN", "花台"),
         furn("RF.BED.E2", "PLANTER", [5.0, -0.7, 6.6, 0.5], 0.45, "EAST_GARDEN", "花台"),
         plant("RF.TREE3", 8.1, 6.3, 0.5, 3.5, "EAST_GARDEN", "景觀樹", "planter")]
    for (i, (x, y)) in enumerate(((4.6, 2.6), (8.4, 2.6), (4.6, 6.4), (8.4, 6.4))):
        F.append(furn(f"RF.PAV.POST{i}", "PAVILION_POST", [x - 0.08, y - 0.08, x + 0.08, y + 0.08], 3.0, "EAST_GARDEN", "涼亭柱（戶外）"))
    C = core_checks("ROOF") + [
        check("RF.RING_S", "環狀步道（南）", "roof_path", 1.8, "y", -5.7, (-8.4, 8.4)),
        check("RF.RING_N", "環狀步道（北）", "roof_path", 1.8, "y", -1.7, (-8.0, 8.0)),
        check("RF.RING_W", "環狀步道（西）", "roof_path", 1.8, "x", -7.7, (-6.4, -1.0)),
        check("RF.RING_E", "環狀步道（東）", "roof_path", 1.8, "x", 7.7, (-6.4, -1.0)),
        check("RF.SPUR", "涼亭步道", "roof_path", 1.8, "x", 7.7, (-0.5, 2.4)),
        check("RF.PH_DOOR", "屋頂梯廳南出口", "door_public", 1.2, "x", 0.0, (-0.5, -0.5)),
        check("RF.PH_DOOR_E", "屋頂梯廳東出口", "door_public", 1.2, "y", 1.4, (3.2, 3.2))]
    P = [("電梯A→花園", "ELEVATOR_A_EXIT", "RING"), ("電梯B→花園", "ELEVATOR_B_EXIT", "RING"), ("樓梯→花園", "STAIR_EXIT", "RING"),
         ("步道→西側長椅", "RING", "ANC.RF.BENCH1"), ("步道→東側長椅", "RING", "ANC.RF.BENCH2"), ("電梯→涼亭", "ELEVATOR_B_EXIT", "ANC.RF.PAVILION"),
         ("環狀步道 西南角", "RING", "P.RING_SW"), ("環狀步道 東南角", "RING", "P.RING_SE"), ("環狀步道 西北角", "RING", "P.RING_NW")]
    pts = {"P.RING_SW": [-7.7, -5.7], "P.RING_SE": [7.7, -5.7], "P.RING_NW": [-7.7, -1.7], "RING": [0.0, -1.7]}
    return dict(walls=W, rooms=R, furniture=F, checks=C, paths=P, points=pts, terraces=[], open_roof=True,
                ring=dict(outer=[-8.6, -6.6, 8.6, -0.8], inner=[-6.8, -4.8, 6.8, -2.6], width=1.8))

LAYOUTS = {"LOBBY": layout_lobby(), "REC": layout_rec(), "OFFICE": layout_office(), "RES": layout_res(), "ROOF": layout_roof()}
# standing human proxies (graybox validation only): in lift queues, at counters, inside rooms — never on a required check line
HUMANS = {"LOBBY": [(-2.75, 3.1), (-5.0, -3.2), (-4.1, -1.35), (5.2, -4.6), (-6.3, -4.6)],
          "REC": [(2.75, 3.1), (1.9, -1.6), (6.6, -4.0)],
          "OFFICE": [(-2.75, 3.1), (-6.4, -3.1), (6.0, 1.0), (4.2, 5.0)],
          "RES": [(2.75, 3.1), (-2.5, -5.2), (7.6, -2.0)],
          "ROOF": [(-4.6, 2.0), (5.0, 3.4)]}
for _t, _L in LAYOUTS.items(): _L["humans"] = [dict(pos=list(p), radius=0.28, height=1.75) for p in HUMANS[_t]]

# ------------------------------------------------------------------ dynamic floor stack
def floor_stack(project_ids, residential_floors=None, eligible_employees=0):
    off = max(1, len(project_ids))
    res = residential_floors if residential_floors is not None else max(1, math.ceil(eligible_employees/2))
    stack = [("FL-LOBBY", "LOBBY", None), ("FL-REC", "REC", None)]
    for i in range(off):
        pid = project_ids[i] if i < len(project_ids) else None
        stack.append((f"FL-OFF-{pid}" if pid else "FL-OFF-VACANT-01", "OFFICE", pid))
    for i in range(res): stack.append((f"FL-RES-{i + 1:03d}", "RES", None))
    out = []; z = 0.0
    for n, (sid, t, pid) in enumerate(stack, 1):
        out.append(dict(stable_id=sid, type=t, level_no=n, label=f"{n}F", z=round(z, 3), h=FLOOR_TYPES[t]["h"], project_id=pid,
                        units=["A", "B"] if t == "RES" else []))
        z += FLOOR_TYPES[t]["h"]
    out.append(dict(stable_id="FL-ROOF", type="ROOF", level_no=None, label="RF", z=round(z, 3), h=FLOOR_TYPES["ROOF"]["h"], project_id=None, units=[]))
    return out

SCENARIOS = {
    "S0_empty": dict(projects=[], employees=0),
    "S1_1p_1e": dict(projects=["P001"], employees=1),
    "S2_2p_4e": dict(projects=["P001", "P002"], employees=4),
    "S3_3p_5e": dict(projects=["P001", "P002", "P003"], employees=5),
    "S5_5p_10e": dict(projects=[f"P{i:03d}" for i in range(1, 6)], employees=10),
    "S10_10p_25e": dict(projects=[f"P{i:03d}" for i in range(1, 11)], employees=25),
}
GRAYBOX_SCENARIO = "S2_2p_4e"         # built in Blender for Phase 2 (both office and residential floors repeat)

# ------------------------------------------------------------------ write JSON
def write_all():
    os.makedirs(BP, exist_ok=True)
    def dump(name, obj):
        with open(os.path.join(BP, name), "w", encoding="utf-8") as fh: json.dump(obj, fh, ensure_ascii=False, indent=1)
    stacks = {k: floor_stack(v["projects"], eligible_employees=v["employees"]) for k, v in SCENARIOS.items()}
    core = dict(version=VERSION, note="唯一交通核心資料來源；所有樓層只改變 Z 標高與樓梯踏階／平台。",
                stair=dict(box_interior=STAIR_IN, lanes=dict(W=STAIR_LANE_W, E=STAIR_LANE_E), well=STAIR_WELL,
                           well_guard="梯井 0.20 m：沿每一梯段設 1.0 m 高玻璃欄杆（不做全高梯井牆，避免 1F 雙 U 平台被上層梯井牆壓低淨高）",
                           walls=dict(E=STAIR_WALL_E, S=STAIR_WALL_S), front_landing=FRONT_LANDING, door=STAIR_DOOR,
                           handrail_projection_m=0.05, clear_width_m=round(LANE_W - 0.10, 3), headroom_min_m=2.2,
                           box_sized_by="2F（4.8 m，雙跑 14 級／跑）：梯段 3.64 m＋前後平台 1.8 m ×2 = 7.24 m ≤ 樓梯間淨深 7.24 m；1F 6.0 m 改為同一樓梯間內四跑（雙 U）"),
                elevators={k: dict(shaft=LIFT_SHAFT[k], car_interior=LIFT_CAR_IN[k], door=LIFT_DOOR[k], door_faces="-Y",
                                   queue=QUEUE[k], exit_zone=EXIT_ZONE[k]) for k in "AB"},
                lift_core=LIFT_CORE, lift_walls=LIFT_WALLS, mep=MEP, lift_lobby=LIFT_LOBBY, public_hall=HALL,
                slab_openings=SLAB_OPENINGS, anchors=CORE_ANCHORS, centerline_check=dict(lifts_center_x=round((LIFT_SHAFT["A"][0] + LIFT_SHAFT["B"][2])/2, 3)),
                collision_bounds=dict(stair=[STAIR_IN[0], STAIR_WALL_S[1], STAIR_WALL_E[2], INNER[3]], lifts=LIFT_CORE, mep=MEP))
    dump("VerticalCoreBlueprint.json", core)
    dump("StaircaseSpec.json", dict(version=VERSION, per_floor_type=STAIRS, rule="踏階 16–18 cm、踏深 28 cm、淨寬 1.5 m（扶手間）、平台 1.8 m、頭部淨高 ≥ 2.2 m"))
    dump("ElevatorSpec.json", dict(version=VERSION, count=2, shaft_m=[2.8, 3.0], car_interior_m=[2.0, 2.2], door_clear_m=1.2, capacity=6,
                                   lobby_depth_min_m=3.0, serves="all floors + RF", runtime_states=["IDLE", "MOVING_UP", "MOVING_DOWN", "ARRIVING",
                                   "DOOR_OPENING", "ALIGHTING", "BOARDING", "DOOR_CLOSING", "OUT_OF_SERVICE"],
                                   note="Phase 2 只建立幾何（井道、車廂、門）；Runtime 調度屬 Phase 6"))
    dump("FloorRegistry.json", dict(version=VERSION, rule=dict(office="officeFloorCount = max(1, projectCount)",
                                    residential="residentialFloorCount = max(1, ceil(eligibleEmployeeCount/2))（另受既有分配與保留政策影響）",
                                    order="1F 接待 → 2F 娛樂 → 辦公層 → 住宅層 → RF", stable_id="樓層 Stable ID 與樓層編號分離"),
                                    floor_types=FLOOR_TYPES, scenarios={k: dict(input=SCENARIOS[k], stack=v) for k, v in stacks.items()},
                                    graybox_scenario=GRAYBOX_SCENARIO))
    dump("FloorLayouts.json", dict(version=VERSION, layouts=LAYOUTS))
    rooms = {t: L["rooms"] for t, L in LAYOUTS.items()}
    dump("RoomRegistry.json", dict(version=VERSION, rooms=rooms))
    off = LAYOUTS["OFFICE"]
    desks = [dict(id=d["id"], role=("lead" if d["id"] in off["desks"]["lead"] else "visitor" if d["id"] in off["desks"]["visitor"] else "agent"),
                  rect=d["rect"], anchors=d["anchors"], states=["Assigned", "Temporary", "Visitor", "Shared", "Reserved", "Occupied", "Available"])
             for d in off["furniture"] if d["type"] == "DESK" and d["room"] == "OPEN"]
    dump("DeskRegistry.json", dict(version=VERSION, per_office_floor=desks, capacity=dict(lead=2, agent=4, visitor=2, total=8, configurable=True),
                                   lobby_temporary=[d["id"] for d in LAYOUTS["LOBBY"]["furniture"] if d["type"] == "DESK"]))
    anchors = {t: [a for f in L["furniture"] for a in f["anchors"]] for t, L in LAYOUTS.items()}
    dump("FurnitureAnchors.json", dict(version=VERSION, core=CORE_ANCHORS, per_floor_type=anchors))
    dump("NavigationSpec.json", dict(version=VERSION, agent_radii_m=[0.28, 0.35, 0.40], agent_heights_m=[1.5, 1.95],
                                     body_band_m=[0.05, 1.95], cell_m=0.05,
                                     required_clearances={t: L["checks"] for t, L in LAYOUTS.items()},
                                     required_paths={t: L["paths"] for t, L in LAYOUTS.items()},
                                     negative_paths={t: L.get("negative_paths", []) for t, L in LAYOUTS.items()},
                                     cross_floor=["1F→任一辦公層", "辦公A→辦公B", "辦公→娛樂", "辦公→住宅", "住宅→屋頂", "屋頂→1F出口",
                                                  "電梯A 抵達所有樓層", "電梯B 抵達所有樓層", "樓梯逐層抵達所有樓層"],
                                     node_names=list(CORE_ANCHORS) + ["FLOOR_ENTRY", "FLOOR_EXIT", "MAIN_CORRIDOR", "ROOM_ENTRY", "ROOM_EXIT",
                                                                       "DESK_INTERACTION", "FURNITURE_INTERACTION"]))
    total = {t: dict(h=FLOOR_TYPES[t]["h"]) for t in FLOOR_TYPES}
    dump("BuildingBlueprint.json", dict(
        version=VERSION, project="AI Green Tower V3.1 — Boutique Vertical AI Campus",
        coordinates=dict(system="Blender Z-up, 1 unit = 1 m, origin = 1F finished floor centre, front = −Y, left = −X",
                         runtime_threejs="Runtime X = Blender X, Runtime Y = Blender Z, Runtime Z = −Blender Y（glTF 匯出器已做轉換，不得重複）"),
        body=dict(outer=OUTER, inner=INNER, width_m=18.0, depth_m=14.0, gross_area_m2=252.0),
        walls_m=dict(exterior=EXT_T, core=CORE_T, demising=DEMISE_T, partition=PART_T, glass_partition=GLASS_T, slab=SLAB_T),
        floor_types=FLOOR_TYPES, stair=dict(per_floor_type={k: dict(risers=v["risers"], riser_m=v["riser_m"], flights=v["flights"]) for k, v in STAIRS.items()}),
        terraces={t: L["terraces"] for t, L in LAYOUTS.items()}, layouts_file="FloorLayouts.json", core_file="VerticalCoreBlueprint.json",
        registry_file="FloorRegistry.json", graybox_scenario=GRAYBOX_SCENARIO, graybox_stack=stacks[GRAYBOX_SCENARIO],
        sizing=dict(conclusion="18 × 14 m 足以容納左側樓梯、中央雙電梯、4.05 m 深公共走廊與兩戶各 ≥ 20 坪住宅；不需放大建築主體。",
                    unit_shell_m2=dict(A=round((3.1 - INNER[0])*(-0.6 - INNER[1]) - (STAIR_WALL_E[2] - INNER[0])*0.09, 2),
                                       B=round((INNER[2] - B_X0)*(INNER[3] - INNER[1]) + 0.1*(INNER[3] - 3.55), 2)),
                    need_m2=round(20*PING, 2))))
    dump("StructuralGrid.json", dict(version=VERSION, system="外牆承重＋左側樓梯核心牆＋中央電梯核心牆＋板內長跨扁梁（視覺結構，虛擬建築不宣稱符合法規）",
                                     interior_columns=0, load_paths=["四面外牆（250 mm）", "樓梯間剪力牆（200 mm）", "電梯核心剪力牆（200 mm）",
                                     "設備管道牆", "320 mm 樓板（跨距 ≤ 9.0 m：外牆至核心）", "露台：樓板懸臂 2.4 m＋護欄"],
                                     max_span_m=dict(x=round(INNER[2] - LIFT_CORE[2], 2), y=round(HALL[1] - INNER[1], 2)),
                                     legacy="V2 的 18×24 m 退縮量體、立面柱與轉換扁梁已不再使用（保留於 git tag legacy-v2-wip）"))
    dump("MaterialManifest.json", dict(version=VERSION, phase="Phase 2 Graybox：僅使用中性灰階材質區分構件；正式 PBR 材質屬 Phase 3",
                                       graybox={"GB_ext_wall": [0.82, 0.80, 0.77], "GB_core": [0.62, 0.60, 0.58], "GB_partition": [0.92, 0.91, 0.89],
                                                "GB_glass": [0.70, 0.82, 0.88, 0.25], "GB_floor": [0.74, 0.72, 0.69], "GB_ceiling": [0.95, 0.95, 0.95],
                                                "GB_door": [0.55, 0.42, 0.30], "GB_proxy_furniture": [0.36, 0.55, 0.78], "GB_proxy_human": [0.92, 0.55, 0.20],
                                                "GB_plant_proxy": [0.35, 0.62, 0.36], "GB_stair": [0.70, 0.68, 0.65], "GB_lift_car": [0.45, 0.47, 0.52]}))
    dump("AssetManifest.json", dict(version=VERSION, phase="Phase 2", formal_assets=[], proxies="PROXY_FURNITURE / PROXY_HUMAN（真實尺寸占位，不得出現在正式渲染）",
                                    vegetation="Phase 2 只放植栽占位（PLANT_PROXY）；V2 的 Poly Haven 植栽庫保留，正式選用屬 Phase 3"))
    return stacks

if __name__ == "__main__":
    st = write_all()
    for k, s in st.items(): print(k, [f"{f['label']}:{f['type']}" for f in s])
    for t, s in STAIRS.items(): print(t, s["risers"], s["riser_m"], s["run_m"])
