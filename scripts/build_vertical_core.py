"""AI Green Tower V3.1 — fixed vertical core (left stair + central twin lifts) for the Blender graybox.

Executed inside Blender by build_architecture.py (shared namespace: make_obj, col, CORE, STAIRS, BB, SLAB …).
Core walls themselves are part of every floor layout (FloorLayouts.json → CORE.*); this file adds what spans
floors: stair flights / landings / handrails, lift pits, cars, landing-door call buttons, overrun and penthouse roof.
"""
import math

def _rail_hex(x0, x1, ya, za, yb, zb, t=0.05):
    """Sloped handrail bar (x0..x1 wide, t tall) from (ya, za) to (yb, zb)."""
    return [(x0, ya, za - t), (x1, ya, za - t), (x1, yb, zb - t), (x0, yb, zb - t),
            (x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]

def build_stair(fl):
    """Flights from this floor's finished level up to the next floor (fixed box; flight count by floor height)."""
    t, Z, floor = fl["type"], fl["z"], fl["stable_id"]
    S = STAIRS[t]; r = S["riser_m"]; T = S["tread_m"]
    steps, land, hexes, glass = [], [], [], []
    for seg in S["segments"]:
        if "landing" in seg:
            x0, y0, x1, y1 = seg["rect"]; z = Z + seg["z"]
            land.append((x0, y0, z - 0.2, x1, y1, z)); continue
        l0, l1 = seg["lane"]; d = 1 if seg["y_to"] > seg["y_from"] else -1
        z0 = Z + seg["z_from"]
        for i in range(1, seg["treads"] + 1):
            ya = seg["y_from"] + (i - 1)*T*d; yb = seg["y_from"] + i*T*d
            top = z0 + i*r
            steps.append((l0, min(ya, yb), max(z0, top - 0.45), l1, max(ya, yb), top))
        # handrails 0.9 m above the nosing line, 50 mm projection on both sides of the 1.6 m lane
        za, zb = z0 + r + 0.9, Z + seg["z_to"] + 0.9
        for (a, b) in ((l0, l0 + 0.05), (l1 - 0.05, l1)):
            hexes.append(_rail_hex(a, b, seg["y_from"], za, seg["y_to"], zb))
        # well guard: 1.0 m glass balustrade along the flight inside the 0.20 m well (no full-height well wall)
        wx0, wx1 = CORE["stair"]["well"]; wm = (wx0 + wx1)/2
        glass.append(_rail_hex(wm - 0.015, wm + 0.015, seg["y_from"], za + 0.1, seg["y_to"], zb + 0.1, t=1.3))
    make_obj(f"{floor}.STAIR.FLIGHTS", steps, "GB_stair", "CORE_STAIRCASE_LEFT", floor, eid="STAIR.FLIGHTS", module="StaircaseModule",
             collide=True, extra=dict(risers=S["risers"], riser_m=r, tread_m=T, flights=S["flights"], clear_width_m=S["clear_width_m"]))
    if land:
        make_obj(f"{floor}.STAIR.LANDINGS", land, "GB_stair", "CORE_STAIRCASE_LEFT", floor, eid="STAIR.LANDINGS", module="StaircaseModule",
                 collide=True)
    make_obj(f"{floor}.STAIR.HANDRAILS", [], "GB_lift_car", "CORE_STAIRCASE_LEFT", floor, eid="STAIR.HANDRAILS", module="StaircaseModule",
             collide=True, hexes=hexes)
    make_obj(f"{floor}.STAIR.WELL_GUARD", [], "GB_glass", "CORE_STAIRCASE_LEFT", floor, eid="STAIR.WELL_GUARD", module="StaircaseModule",
             collide=True, hexes=glass)
    STAIR_LOG.append(dict(floor=floor, type=t, z=Z, risers=S["risers"], riser_m=r, flights=S["flights"],
                          top_z=round(Z + S["segments"][-1]["z_to"], 3)))

def build_lifts(stack):
    E = CORE["elevators"]; W = CORE["lift_walls"]
    roof = stack[-1]; Zr = roof["z"]; PH = BB["floor_types"]["ROOF"]["h"]
    # pit (1.5 m) below 1F: shaft walls + pit floor
    pit = [(r[0], r[1], -1.5, r[2], r[3], -SLAB) for r in (W["W"], W["E"], W["MID"], W["S"])]
    pit += [(W["W"][0], 6.75, -1.5, W["E"][2], 7.0, -SLAB)]
    pit += [(W["W"][0], 3.55, -1.82, W["E"][2], 7.0, -1.5)]
    make_obj("CORE.LIFT.PIT", pit, "GB_core", "CORE_STRUCTURAL_WALLS", None, eid="LIFT.PIT", module="ElevatorShaftModule")
    # overrun above the roof penthouse
    top = Zr + PH
    ovr = [(r[0], r[1], top, r[2], r[3], top + 1.4) for r in (W["W"], W["E"], W["S"])]
    ovr += [(W["W"][0], 6.75, top, W["E"][2], 7.0, top + 1.4), (W["W"][0], 3.55, top + 1.4, W["E"][2], 7.0, top + 1.65)]
    make_obj("CORE.LIFT.OVERRUN", ovr, "GB_core", "CORE_STRUCTURAL_WALLS", None, eid="LIFT.OVERRUN", module="ElevatorShaftModule")
    # penthouse roof slab (stair + MEP + hall), lift core excluded (overrun sits on it)
    ph = rect_minus([-9.0, -0.69, 3.3, 7.0], [[W["W"][0], 3.55, W["E"][2], 7.0]])
    make_obj("RF.PENTHOUSE.ROOF", [(r[0], r[1], top - SLAB, r[2], r[3], top) for r in ph], "GB_ext_wall", "ARCH_STRUCTURE", roof["stable_id"],
             eid="PENTHOUSE.ROOF", module="RooftopModule")
    # cars: A parked at 1F, B parked at the second office floor (shows both cars at different levels)
    park = {"A": stack[0], "B": next((f for f in stack if f["type"] == "OFFICE" and f["stable_id"] != stack[2]["stable_id"]), stack[1])}
    for k in "AB":
        x0, y0, x1, y1 = E[k]["car_interior"]; z = park[k]["z"]; tw = 0.05
        car = [(x0 - tw, y0 - tw, z - 0.15, x1 + tw, y1 + tw, z),                      # floor
               (x0 - tw, y0 - tw, z + 2.45, x1 + tw, y1 + tw, z + 2.55),               # roof
               (x0 - tw, y1, z, x1 + tw, y1 + tw, z + 2.45),                           # back
               (x0 - tw, y0 - tw, z, x0, y1, z + 2.45), (x1, y0 - tw, z, x1 + tw, y1, z + 2.45),
               (x0, y0 - tw, z + 2.2, x1, y0, z + 2.45),                               # door head
               (x0, y0 - tw, z, E[k]["door"]["center"] - 0.6, y0, z + 2.2), (E[k]["door"]["center"] + 0.6, y0 - tw, z, x1, y0, z + 2.2)]
        make_obj(f"CORE.LIFT.{k}.CAR", car, "GB_lift_car", f"CORE_ELEVATOR_CENTER_{k}", None, eid=f"LIFT.{k}.CAR",
                 module="ElevatorCabinModule", extra=dict(parked_floor=park[k]["stable_id"], capacity=6, interior_m=[2.0, 2.2]))
    # per-floor call buttons + position indicators on the lobby face
    for fl in stack:
        Z = fl["z"]; f = fl["stable_id"]
        for k in "AB":
            c = E[k]["door"]["center"]; side = -1 if k == "A" else 1
            bx = c + side*0.95
            make_obj(f"{f}.LIFT.{k}.CALL", [(bx - 0.06, 3.51, Z + 1.0, bx + 0.06, 3.55, Z + 1.25)], "GB_lift_car",
                     f"CORE_ELEVATOR_CENTER_{k}", f, eid=f"LIFT.{k}.CALL", module="ElevatorDoorModule", extra=dict(device="call_button"))
            make_obj(f"{f}.LIFT.{k}.DISPLAY", [(c - 0.3, 3.51, Z + 2.45, c + 0.3, 3.55, Z + 2.65)], "GB_queue",
                     f"CORE_ELEVATOR_CENTER_{k}", f, eid=f"LIFT.{k}.DISPLAY", module="ElevatorDoorModule", extra=dict(device="floor_display"))
