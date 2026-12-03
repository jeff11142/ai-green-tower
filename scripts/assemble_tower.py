# Phase 4 — dynamic floor assembly from modules (spec §04 / §44). Run in a background Blender on the modules file:
#   blender.exe -b blender/master/ai_green_tower_v3_modules.blend --python scripts/assemble_tower.py [-- render]
# For every scenario in blueprints/FloorRegistry.json a scene ASM_<scenario> is built from collection instances of the
# module collections (no geometry is copied: one OfficeModule mesh set serves every office floor). Floor z comes only from
# the registry. Writes
#   blender/master/ai_green_tower_v3_assembled.blend
#   blueprints/assembly/<scenario>.json             floor list: stable id, module, z, height, project, units
#   validation/ASSEMBLY_TEST.json / .md             the §44 checks per scenario (PASS / FAIL / NOT TESTED)
#   renders/phase4/asm_<scenario>.png               (with "-- render")
import bpy, json, os, sys, math
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
DST = os.path.join(ROOT, "blender", "master", "ai_green_tower_v3_assembled.blend")
REG = json.load(open(os.path.join(ROOT, "blueprints", "FloorRegistry.json"), encoding="utf-8"))
MAN = json.load(open(os.path.join(ROOT, "blueprints", "ModuleManifest.json"), encoding="utf-8"))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MOD_OF = {m["floor_type"]: name for name, m in MAN["modules"].items() if m.get("floor_type")}
R = []
def res(scn, id, name, status, detail=""): R.append(dict(scenario=scn, id=id, name=name, status=status, detail=detail))

def scene_for(scn):
    base = bpy.data.scenes[0]
    sc = bpy.data.scenes.get(f"ASM_{scn}") or base.copy()
    sc.name = f"ASM_{scn}"
    for c in list(sc.collection.children): sc.collection.children.unlink(c)
    for o in list(sc.collection.objects):
        if o.type != "LIGHT": sc.collection.objects.unlink(o)        # keep the sun
    return sc

def inst(sc, col, name, z, props):
    e = bpy.data.objects.new(name, None)
    e.instance_type = "COLLECTION"; e.instance_collection = bpy.data.collections[col]
    e.location = (0, 0, z)
    for k, v in props.items(): e[k] = v if v is not None else ""
    sc.collection.objects.link(e)
    return e

def assemble(scn, stack):
    sc = scene_for(scn)
    floors = []
    for f in stack:
        m = MOD_OF[f["type"]]
        inst(sc, m, f"{scn}.{f['stable_id']}", f["z"], dict(stable_id=f["stable_id"], module=m, floor_type=f["type"], label=f["label"],
                                                 project_id=f.get("project_id"), units=",".join(f.get("units", []))))
        floors.append(dict(stable_id=f["stable_id"], module=m, module_id=MAN["modules"][m]["stable_id"], z=f["z"],
                           height=MAN["modules"][m]["floor_height"], label=f["label"], project_id=f.get("project_id"),
                           units=f.get("units", [])))
    lob = stack[0]["z"]; roof = stack[-1]["z"]
    inst(sc, "LiftPit", f"{scn}.LIFT.PIT", lob, dict(module="LiftPit"))
    inst(sc, "LiftOverrun", f"{scn}.LIFT.OVERRUN", roof, dict(module="LiftOverrun"))
    for k in ("A", "B"):
        inst(sc, f"ElevatorCabinModule.{k}", f"{scn}.LIFT.{k}.CAR", lob, dict(module=f"ElevatorCabinModule.{k}", parked_at=stack[0]["stable_id"]))
    os.makedirs(os.path.join(ROOT, "blueprints", "assembly"), exist_ok=True)
    json.dump(dict(scenario=scn, input=REG["scenarios"][scn].get("input"), floors=floors,
                   core=dict(pit_z=lob, overrun_z=roof, cabins_parked=stack[0]["stable_id"]), roof_top_z=roof + MAN["modules"][MOD_OF["ROOF"]]["floor_height"]),
              open(os.path.join(ROOT, "blueprints", "assembly", f"{scn}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return sc, floors

def check(scn, sc, floors, prev):
    types = [f["module"] for f in floors]
    off = [i for i, f in enumerate(floors) if f["module"] == MOD_OF["OFFICE"]]
    rsd = [i for i, f in enumerate(floors) if f["module"] == MOD_OF["RES"]]
    res(scn, "ASM.OFFICE_MIN", "最少一層辦公室", "PASS" if off else "FAIL", f"{len(off)} 層")
    res(scn, "ASM.RES_MIN", "最少一層住宅", "PASS" if rsd else "FAIL", f"{len(rsd)} 層")
    bad = [f["stable_id"] for f in floors if f["module"] == MOD_OF["RES"] and f["units"] != ["A", "B"]]
    subs = MAN["modules"][MOD_OF["RES"]]["submodules"]
    res(scn, "ASM.RES_TWO_UNITS", "每層住宅固定兩戶（模組含 Unit A／B）", "PASS" if not bad and "ResidentialUnitA" in subs and "ResidentialUnitB" in subs else "FAIL",
        f"不符：{bad or '無'}")
    res(scn, "ASM.OFFICE_BELOW_RES", "辦公樓層位於住宅下方", "PASS" if off and rsd and max(off) < min(rsd) else "FAIL", f"辦公 idx {off}／住宅 idx {rsd}")
    res(scn, "ASM.ROOF_TOP", "屋頂永遠位於最上方", "PASS" if types[-1] == MOD_OF["ROOF"] and types.count(MOD_OF["ROOF"]) == 1 else "FAIL", types[-1])
    # elevations: z(i+1) = z(i) + module floor height (registry vs module data)
    errs = [f"{a['stable_id']}→{b['stable_id']}" for a, b in zip(floors, floors[1:]) if abs(a["z"] + a["height"] - b["z"]) > 0.001]
    insts = {o["stable_id"]: o for o in sc.collection.objects if o.get("stable_id")}
    zerr = [f["stable_id"] for f in floors if abs(insts[f["stable_id"]].location.z - f["z"]) > 0.0005]
    res(scn, "ASM.ELEVATIONS", "樓層標高正確（樓高累加＝登錄表 z）", "PASS" if not errs and not zerr else "FAIL", f"累加錯：{errs or '無'}；實例錯：{zerr or '無'}")
    # stair / lift / slab openings: same plan position in every module used here
    ids = ("ANCHOR.STAIR", "ANCHOR.LIFT_A", "ANCHOR.LIFT_B")
    ref = {a["id"]: a for a in MAN["modules"][types[0]]["connection_anchors"]}
    diff = []
    for m in set(types):
        an = {a["id"]: a for a in MAN["modules"][m]["connection_anchors"]}
        for i in ids + tuple(k for k in ref if k.startswith("ANCHOR.OPENING")):
            if an.get(i, {}).get("rect") != ref[i].get("rect"): diff.append(f"{m}:{i}")
    res(scn, "ASM.CORE_XY", "樓梯與雙電梯水平位置不變、樓板開口一致", "PASS" if not diff else "FAIL", f"不一致：{diff or '無'}")
    # shafts / stairs present on every floor, pit under the lobby, overrun on the roof
    miss = [f["stable_id"] for f in floors if "ElevatorShaftModule" not in MAN["modules"][f["module"]]["submodules"]]
    res(scn, "ASM.SHAFT_CONTINUOUS", "電梯井逐層延伸（每層模組含電梯井，底坑＋機頂）",
        "PASS" if not miss and f"{scn}.LIFT.PIT" in sc.objects and f"{scn}.LIFT.OVERRUN" in sc.objects else "FAIL", f"缺：{miss or '無'}")
    miss = [f["stable_id"] for f in floors if "StaircaseModule" not in MAN["modules"][f["module"]]["submodules"]]
    res(scn, "ASM.STAIR_CONTINUOUS", "樓梯段逐層延伸", "PASS" if not miss else "FAIL", f"缺：{miss or '無'}")
    miss = [f["stable_id"] for f in floors if not MAN["modules"][f["module"]]["navigation"]["walkable_mesh"]]
    res(scn, "ASM.NAV_DATA", "每層都有導航資料（模組 nav mesh＋路徑）", "PASS" if not miss else "FAIL", f"缺：{miss or '無'}")
    # identity: floors that exist in the previous (smaller) scenario keep id, type, project, units
    if prev:
        p = {f["stable_id"]: f for f in prev}
        chg = [f["stable_id"] for f in floors if f["stable_id"] in p and
               (p[f["stable_id"]]["module"], p[f["stable_id"]]["project_id"], p[f["stable_id"]]["units"]) != (f["module"], f["project_id"], f["units"])]
        res(scn, "ASM.IDENTITY_STABLE", "既有樓層／專案／住宅分配身分保持一致（對照前一情境）", "PASS" if not chg else "FAIL", f"變動：{chg or '無'}")
    res(scn, "ASM.NO_GEOMETRY_COPY", "組裝只用集合實例（共用 Mesh），未複製幾何",
        "PASS" if all(o.type in ("EMPTY", "LIGHT") for o in sc.collection.objects) else "FAIL",
        f"{sum(o.type == 'EMPTY' for o in sc.collection.objects)} 個實例")
    res(scn, "ASM.RIDERS_SAFE", "重新配置時搭乘電梯／使用樓梯的人員不落入不存在樓層", "NOT TESTED", "需執行期 Agent 模擬（Phase 5／6）")

def render(sc, scn, top):
    vs = sc.view_settings; vs.exposure = 0.0
    try: vs.use_white_balance = False
    except AttributeError: pass
    H = top; k = max(1.0, H / 33.0)
    cam = bpy.data.objects.new(f"CAM_{scn}", bpy.data.cameras.new(f"CAM_{scn}")); sc.collection.objects.link(cam)
    loc = Vector((40 * k, -58 * k, 30 * k * 0.55 + H * 0.35)); tgt = Vector((0.5, 0, H * 0.48))
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 62; cam.data.clip_end = 2000
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1350
    try: sc.render.engine = "CYCLES"
    except TypeError: pass
    sc.cycles.samples = 48; sc.cycles.use_denoising = True
    out = os.path.join(ROOT, "renders", "phase4"); os.makedirs(out, exist_ok=True)
    sc.render.filepath = os.path.join(out, f"asm_{scn}.png")
    bpy.ops.render.render(write_still=True, scene=sc.name)

def main():
    prev = None; built = {}
    for scn, rec in REG["scenarios"].items():
        stack = rec["stack"]
        sc, floors = assemble(scn, stack)
        check(scn, sc, floors, prev); prev = floors; built[scn] = (sc, stack)
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "OPTIX"; prefs.get_devices()
        for d in prefs.devices: d.use = True
    except Exception: pass
    if "render" in ARGS:
        for scn, (sc, stack) in built.items():
            sc.cycles.device = "GPU"
            render(sc, scn, stack[-1]["z"] + 3.6)
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    summary = dict(total=len(R), passed=sum(r["status"] == "PASS" for r in R), failed=sum(r["status"] == "FAIL" for r in R),
                   not_tested=sum(r["status"] == "NOT TESTED" for r in R))
    json.dump(dict(summary=summary, results=R), open(os.path.join(ROOT, "validation", "ASSEMBLY_TEST.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    md = ["# 動態樓層組裝測試（Phase 4，規格 §44）", "",
          f"模組檔：`blender/master/ai_green_tower_v3_modules.blend`；組裝檔：`blender/master/ai_green_tower_v3_assembled.blend`（每個情境一個場景 ASM_*）。", "",
          f"總計 {summary['total']}：PASS {summary['passed']}／FAIL {summary['failed']}／NOT TESTED {summary['not_tested']}", ""]
    for scn in REG["scenarios"]:
        st = REG["scenarios"][scn]["stack"]
        md += [f"## {scn}（{len(st)} 層，屋頂標高 {st[-1]['z']} m）", "", "| 檢查 | 結果 | 說明 |", "|---|---|---|"]
        md += [f"| {r['name']} | {r['status']} | {r['detail']} |" for r in R if r["scenario"] == scn] + [""]
    open(os.path.join(ROOT, "validation", "ASSEMBLY_TEST.md"), "w", encoding="utf-8").write("\n".join(md))
    print("assembly", summary)

main()
