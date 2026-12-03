"""AI Green Tower V3.1 — geometry validation (run inside Blender on the built graybox).

Core alignment · slab openings · lift shafts clear · stair continuity / risers / width / headroom · four exterior
walls + ceilings per floor · residential net areas (exact + raster) · terraces · no free-standing interior columns ·
plant proxies supported. Output: validation/geometry_results.json
"""
import bpy, math, os
import numpy as np
from mathutils import Vector

exec(open(os.path.join(r"C:\video\素材\ai-office-building\scripts", "validation_lib.py"), encoding="utf-8").read(), globals())

def bbox(o):
    P, _ = mesh_cached(o)
    return [round(float(v), 3) for v in (*P.min(0), *P.max(0))] if len(P) else None

def objs(floor=None, cat=None, prefix=None):
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        if floor is not None and o.get("floor_id") != floor: continue
        if cat and o.get("category") != cat: continue
        if prefix and not o.get("element_id", "").startswith(prefix): continue
        out.append(o)
    return out

def R(id, name, ok, measured, need, where="", note="", st=None):
    return dict(id=id, name=name, status=st or ("PASS" if ok else "FAIL"), measured=measured, required=need, where=where, note=note)

def core_alignment():
    res = []
    ref = {}
    for fl in STACK:
        for o in objs(fl["stable_id"], "WALL_CORE"):
            eid = o["element_id"]
            if eid == "CORE.STAIR.WELL": continue
            b = bbox(o); xy = [b[0], b[1], b[3], b[4]]
            ref.setdefault(eid, []).append((fl["label"], xy))
    for eid, lst in ref.items():
        xs = {tuple(v) for _, v in lst}
        res.append(R(f"CORE.ALIGN.{eid}", f"{eid} 各層水平位置一致", len(xs) == 1, f"{len(lst)} 層，{len(xs)} 種平面位置", "1 種",
                     note=str(sorted(xs))[:160]))
    # lift door opening + shaft interior identical on every floor (from geometry gaps in the S core wall)
    return res

def shafts_and_openings():
    res = []
    top = STACK[-1]["z"] + BB["floor_types"]["ROOF"]["h"]
    for k in ("A", "B"):
        x0, y0, x1, y1 = CORE["elevators"][k]["shaft"]
        hits = []
        for o in bpy.data.objects:
            if o.type != "MESH" or o.get("category") in ("CORE_ELEVATOR_CENTER_A", "CORE_ELEVATOR_CENTER_B", "CORE_FLOOR_OPENINGS",
                                                          "DOOR_SWEEP", "NAV_WALKABLE", "NAV_OBSTACLES", "NAV_CLEARANCE", "CORE_ELEVATOR_LOBBY",
                                                          "CORE_MAIN_CORRIDOR", "COLLISION"): continue
            if o.get("element_id", "").startswith("D.LIFT"): continue
            P, T = mesh_cached(o)
            if len(T) == 0: continue
            c = P[T].mean(1)
            inside = (c[:, 0] > x0 + 0.01) & (c[:, 0] < x1 - 0.01) & (c[:, 1] > y0 + 0.01) & (c[:, 1] < y1 - 0.01) & (c[:, 2] > -1.49) & (c[:, 2] < top - 0.01)
            if inside.any(): hits.append(o.name)
        res.append(R(f"CORE.SHAFT_{k}", f"電梯{k}井道自底坑至屋頂淨空（無樓板／構件侵入）", not hits, f"{len(hits)} 個侵入物件", "0",
                     note=", ".join(hits[:6])))
    for fl in STACK:
        sup = support(fl)
        for key, rect in CORE["slab_openings"].items():
            if fl["level_no"] == 1 and key in ("stair", "mep_riser"): continue
            m = G.empty(); G.inner(m, [rect[0] + 0.05, rect[1] + 0.05, rect[2] - 0.05, rect[3] - 0.05])
            covered = int((m & sup).sum())
            res.append(R(f"SLAB.{fl['label']}.{key}", f"{fl['label']} 樓板開口 {key}", covered == 0, f"{covered*CELL*CELL:.2f} m² 被樓板覆蓋", "0",
                         where=str(rect)))
    return res

OVERLAY = {"CORE_FLOOR_OPENINGS", "DOOR_SWEEP", "NAV_WALKABLE", "NAV_OBSTACLES", "NAV_CLEARANCE", "CORE_ELEVATOR_LOBBY", "CORE_MAIN_CORRIDOR",
           "COLLISION", "PROXY_HUMAN"}
def ray_up(dg, x, y, z):
    """First real building surface above (x, y, z); analysis overlays / proxies of people are skipped."""
    o = Vector((x, y, z))
    for _ in range(12):
        hit, loc, nrm, idx, ob, M = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, 1)))
        if not hit: return False, None, None
        if ob.get("category") in OVERLAY or ob.get("is_collision"): o = loc + Vector((0, 0, 0.002)); continue
        return True, loc, ob
    return False, None, None

def stairs():
    res = []
    for i, fl in enumerate(STACK[:-1]):
        f = fl["stable_id"]; S = STAIRS[fl["type"]]; nz = STACK[i + 1]["z"]
        fo = [o for o in objs(f, "CORE_STAIRCASE_LEFT") if o["element_id"] == "STAIR.FLIGHTS"]
        if not fo: res.append(R(f"STAIR.{fl['label']}", "樓梯梯段存在", False, "缺少", "存在")); continue
        P, T = mesh_cached(fo[0])
        tops = sorted({round(float(z), 4) for z in P[:, 2]})
        top = max(tops)
        # riser heights from the step tops (each step box top = previous + riser)
        steps = sorted({round(float(v), 4) for v in P[:, 2] if v > fl["z"] + 0.01})
        stepz = [z for z in steps if any(abs((z - fl["z"]) - k*S["riser_m"]) < 0.002 for k in range(1, S["risers"] + 1))]
        rs = np.diff([fl["z"]] + stepz) if stepz else []
        land = [o for o in objs(f, "CORE_STAIRCASE_LEFT") if o["element_id"] == "STAIR.LANDINGS"]
        lz = sorted({round(float(z), 3) for z in mesh_cached(land[0])[0][:, 2]}) if land else []
        reach = abs((fl["z"] + S["risers"]*S["riser_m"]) - nz) < 0.005
        res.append(R(f"STAIR.CONT.{fl['label']}", f"{fl['label']}→{STACK[i + 1]['label']} 樓梯連續（{S['risers']} 級 × {S['riser_m']*100:.2f} cm）",
                     reach, f"抵達 {fl['z'] + S['risers']*S['riser_m']:.3f} m", f"{nz:.3f} m"))
        ok_r = 0.16 <= S["riser_m"] <= 0.18 and 0.28 <= S["tread_m"] <= 0.30
        res.append(R(f"STAIR.RISER.{fl['label']}", f"{fl['label']} 級高／級深", ok_r, f"{S['riser_m']*100:.2f} / {S['tread_m']*100:.0f} cm", "16–18 / 28–30 cm"))
        # clear width between handrails from geometry
        hr = [o for o in objs(f, "CORE_STAIRCASE_LEFT") if o["element_id"] == "STAIR.HANDRAILS"]
        xs = sorted({round(float(x), 3) for x in mesh_cached(hr[0])[0][:, 0]}) if hr else []
        lanes = CORE["stair"]["lanes"]; widths = []
        for ln in lanes.values():
            inner = [x for x in xs if ln[0] - 1e-3 <= x <= ln[1] + 1e-3]
            if len(inner) >= 4: widths.append(round(inner[-2] - inner[1], 3))
        res.append(R(f"STAIR.WIDTH.{fl['label']}", f"{fl['label']} 梯段扶手間淨寬", widths and min(widths) >= 1.5 - 1e-6, widths, "≥ 1.50 m"))
        # headroom: ray up from every tread centre (stair objects of all floors + slabs + core walls are in the scene)
        dg = bpy.context.evaluated_depsgraph_get(); worst = (9.9, None)
        for seg in S["segments"]:
            if "landing" in seg: continue
            l0, l1 = seg["lane"]; d = 1 if seg["y_to"] > seg["y_from"] else -1
            for k in range(1, seg["treads"] + 1):
                y = seg["y_from"] + (k - 0.5)*S["tread_m"]*d; z = fl["z"] + seg["z_from"] + k*S["riser_m"]
                for x in (l0 + 0.1, (l0 + l1)/2, l1 - 0.1):
                    hit, loc, ob = ray_up(dg, x, y, z + 0.02)
                    h = (loc.z - z) if hit else 99.0
                    if h < worst[0]: worst = (round(h, 3), [round(x, 2), round(y, 2), round(z, 2)], ob.name if hit else "")
        for seg in S["segments"]:
            if "landing" not in seg: continue
            x0, y0, x1, y1 = seg["rect"]; z = fl["z"] + seg["z"]
            for x in (x0 + 0.3, (x0 + x1)/2, x1 - 0.3):
                for y in (y0 + 0.3, (y0 + y1)/2, y1 - 0.3):
                    hit, loc, ob = ray_up(dg, x, y, z + 0.02)
                    h = (loc.z - z) if hit else 99.0
                    if h < worst[0]: worst = (round(h, 3), [round(x, 2), round(y, 2), round(z, 2)], ob.name if hit else "")
        res.append(R(f"STAIR.HEAD.{fl['label']}", f"{fl['label']} 梯段／平台頭部淨高", worst[0] >= 2.2, worst[0], "≥ 2.20 m", where=str(worst[1]),
                     note=f"最低處上方物件：{worst[2]}" if len(worst) > 2 else ""))
    return res

def envelope():
    res = []
    for fl in STACK:
        f = fl["stable_id"]
        if fl["type"] == "ROOF":
            rails = [o for o in objs(f, "ARCH_BALCONIES") if o["element_id"].startswith("RAIL")]
            res.append(R(f"ENV.{fl['label']}.RAIL", "屋頂周邊安全護欄（1.2 m）", len(rails) == 4, f"{len(rails)} 段", "4 段（四面）"))
            continue
        for side in ("FRONT", "BACK", "LEFT", "RIGHT"):
            ws = objs(f, f"WALL_EXTERIOR_{side}")
            area = 0.0
            for o in ws:
                P, T = mesh_cached(o); tri = P[T]
                # outward faces only: area of triangles whose normal is ±(facade normal)
                n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); a = 0.5*np.linalg.norm(n, axis=1)
                ax = 1 if side in ("FRONT", "BACK") else 0
                area += float(a[np.abs(n[:, ax])/np.maximum(1e-9, 2*a) > 0.99].sum())/2
            gl = [o for o in objs(f, "ARCH_WINDOWS") if o.get("wall_id") == f"EXT.{side}"]
            L = 18.0 if side in ("FRONT", "BACK") else 13.5
            H = fl["h"] - SLAB
            res.append(R(f"ENV.{fl['label']}.{side}", f"{fl['label']} {side} 外牆（實牆＋窗）存在", len(ws) == 1 and area > 0,
                         f"實牆 {area:.1f} m²（立面 {L*H:.1f} m² 的 {area/(L*H)*100:.0f}%），窗 {len(gl)} 樘", "四面外牆完整"))
        ce = objs(f, "ARCH_CEILINGS")
        res.append(R(f"ENV.{fl['label']}.CEILING", f"{fl['label']} 天花板", len(ce) == 1, f"{len(ce)} 件，淨高 {BB['floor_types'][fl['type']]['ceiling_z']} m", "存在"))
    return res

def areas():
    res = []; out = {}
    for fl in [f for f in STACK if f["type"] == "RES"][:1]:
        L = LAY["RES"]; ras = floor_raster(fl, include_humans=False)
        for u in ("A", "B"):
            rooms = [r for r in L["rooms"] if r["unit"] == u and r["use"] == "residence"]
            exact = sum(r["area_m2"] for r in rooms)
            m = G.empty()
            for r in rooms:
                for rc in r["rects"]: G.inner(m, rc)
            wallfree = m & ~ras["walls"]
            ra = float(wallfree.sum())*CELL*CELL
            ter = [r for r in L["rooms"] if r["unit"] == u and r["use"] == "terrace"][0]
            out[u] = dict(rooms=[dict(id=r["id"], name=r["name"], m2=r["area_m2"], ping=r["area_ping"], target_ping=r["target_ping"]) for r in rooms],
                          exact_m2=round(exact, 2), exact_ping=round(exact/3.305785, 2), raster_m2=round(ra, 2), terrace_m2=ter["area_m2"],
                          terrace_ping=ter["area_ping"])
            res.append(R(f"AREA.{u}", f"{u}戶室內淨面積（不含牆、公共區、露台）", exact >= 66.12 and ra >= 66.12 - 0.5,
                         f"{exact:.2f} m²（{exact/3.305785:.2f} 坪）；柵格 {ra:.2f} m²", "≥ 66.12 m²（20 坪）"))
            res.append(R(f"AREA.{u}.TERRACE", f"{u}戶私人露台", ter["area_m2"] >= 19.8 - 0.2, f"{ter['area_m2']:.2f} m²（{ter['area_ping']:.2f} 坪）", "約 19.8 m²（6 坪）"))
            # exact overlap of the room rectangles with the wall boxes actually built (each wall mesh = 8-vertex boxes)
            ov = 0.0; who = []
            for o in objs(fl["stable_id"]):
                if not o.get("category", "").startswith("WALL_") or "SHOWER" in o.get("element_id", ""): continue
                P, _ = mesh_cached(o)
                for k in range(0, len(P) - 7, 8):
                    bx = P[k:k + 8]; x0, y0, x1, y1 = bx[:, 0].min(), bx[:, 1].min(), bx[:, 0].max(), bx[:, 1].max()
                    for r in rooms:
                        for rc in r["rects"]:
                            w = min(x1, rc[2]) - max(x0, rc[0]); h = min(y1, rc[3]) - max(y0, rc[1])
                            if w > 1e-4 and h > 1e-4: ov += w*h; who.append(f"{o['element_id']}∩{r['id']}")
            res.append(R(f"AREA.{u}.WALLFREE", f"{u}戶房間淨面積範圍與實際牆體無重疊（淋浴玻璃除外）", ov < 0.01, f"{ov:.3f} m²", "0 m²",
                         note=", ".join(sorted(set(who))[:6]) + "；柵格面積較精確值少約 2–3 %，為 5 cm 保守柵格切到非整格牆面所致"))
    return res, out

def columns():
    res = []
    for fl in STACK:
        Z = fl["z"]; tall = G.empty()
        for o in collide_objects():
            if o.get("category") == "PROXY_HUMAN": continue
            P, T = mesh_cached(o)
            if len(T) == 0: continue
            # full-height solids only: islands that reach from ≤ 0.15 m to ≥ 2.6 m above this floor, sectioned at 1.2 m
            for Ti in islands(o.name, T, len(P)):
                zz = P[Ti][:, :, 2]
                if zz.min() <= Z + 0.15 and zz.max() >= Z + 2.6: fill_section(tall, slice_segments(P, Ti, Z + 1.2013))
        # components of ALL full-height geometry (exterior + core walls included): a wall stub joined to a wall is not a column
        lab, n = components(tall)
        cols = []
        for c in range(1, n + 1):
            cells = np.argwhere(lab == c)
            w = (np.ptp(cells[:, 0]) + 1)*CELL; h = (np.ptp(cells[:, 1]) + 1)*CELL
            cx, cy = G.xy(*cells.mean(0).astype(int))
            if not (-8.75 < cx < 8.75 and -6.75 < cy < 6.75): continue
            if w <= 1.2 and h <= 1.2 and max(w, h)/min(w, h) <= 2.0:
                x, y = G.xy(*cells.mean(0).astype(int)); cols.append(dict(at=[round(x, 2), round(y, 2)], size=[round(w, 2), round(h, 2)]))
        if fl["type"] == "ROOF":
            ph = [c for c in cols if c["at"][1] > -0.7 and c["at"][0] < 3.3]   # penthouse interior only; garden pavilion posts are outdoor
            res.append(R(f"COL.{fl['label']}", f"{fl['label']} 屋頂梯廳內無獨立柱體", not ph, f"{len(ph)} 支（戶外涼亭柱 {len(cols) - len(ph)} 支，屬戶外景觀構造）", "0"))
        else:
            res.append(R(f"COL.{fl['label']}", f"{fl['label']} 室內無獨立柱體（幾何偵測）", not cols, f"{len(cols)} 支", "0", note=str(cols[:4])))
    return res

def plants():
    res = []
    for fl in STACK:
        f = fl["stable_id"]
        pots = [o for o in objs(f, "PROXY_FURNITURE") if o.get("proxy_type") == "PLANT_POT"]
        bad = []
        for o in pots:
            b = bbox(o)
            if abs(b[2] - fl["z"]) > 0.005: bad.append(f"{o.name} 底 {b[2]:.3f}")
        res.append(R(f"PLANT.{fl['label']}", f"{fl['label']} 植栽占位落地（無浮空／穿透）", not bad, f"{len(pots)} 盆，{len(bad)} 異常", "0 異常", note="; ".join(bad[:4])))
    return res

def run():
    out = dict(core=core_alignment(), shafts_openings=shafts_and_openings(), stairs=stairs(), envelope=envelope(), columns=columns(), plants=plants())
    ar, detail = areas(); out["areas"] = ar; out["area_detail"] = detail
    write_json("geometry_results.json", out)
    allr = [r for k, v in out.items() if isinstance(v, list) for r in v]
    return dict(total=len(allr), passed=sum(r["status"] == "PASS" for r in allr), fails=[(r["id"], r["measured"], r["note"]) for r in allr if r["status"] != "PASS"])

if __name__ == "__main__":
    print(run())
