# Golden Floor shared library (run inside Blender): PBR materials + detailed-geometry kit.
#   * Materials: Poly Haven CC0 textures from blueprints/GoldenAssetManifest.json (blender/assets/golden/textures),
#     real-size mapping through metre-based UVs (so the same mapping survives GLB export), plus procedural PBR
#     metals / glass / ceramics / emissive LEDs (colour temperature via blackbody).
#   * Kit: builds one multi-material mesh per item from bevelled boxes, hexahedra, prisms and cylinders in a local
#     furniture frame (u = along the back wall, v = away from it, z = up from the finished floor).
import bpy, bmesh, json, math, os
from mathutils import Matrix, Vector

ROOT = r"C:\video\素材\ai-office-building"
MAN = json.load(open(os.path.join(ROOT, "blueprints", "GoldenAssetManifest.json"), encoding="utf-8"))

# ------------------------------------------------------------------ colour temperature
def kelvin_rgb(k):
    """Approximate sRGB-linear colour of a blackbody (Tanner Helland fit), used for lights."""
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * ((t - 60) ** -0.1332047592)
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * ((t - 60) ** -0.0755148492)
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    c = [max(0, min(255, v)) / 255 for v in (r, g, b)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

# ------------------------------------------------------------------ materials
def _nodes(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.location = (200, 0)
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return nt, bs, out

def _img(rel, data):
    p = os.path.join(ROOT, rel)
    im = bpy.data.images.load(p, check_existing=True)
    if data: im.colorspace_settings.is_data = True
    return im

def tex_mat(name, tid, tint=None, rough_mul=1.0, size=None, metallic=0.0, coat=0.0, sheen=0.0, normal=1.0, sat=1.0):
    """PBR material from a Poly Haven texture set; UVs are in metres, mapping scale = 1 / real size."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    T = MAN["textures"][tid]; s = size or T["size_m"][0] / 1000.0
    m = bpy.data.materials.new(name); nt, bs, _ = _nodes(m)
    uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-1100, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-900, 0); mp.inputs["Scale"].default_value = (1/s, 1/s, 1)
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
    def it(key, data, y):
        n = nt.nodes.new("ShaderNodeTexImage"); n.location = (-600, y); n.image = _img(T["maps"][key], data)
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    d = it("Diffuse", False, 300)
    col = d.outputs["Color"]
    if abs(sat - 1) > 1e-3:
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.location = (-400, 300); hs.inputs["Saturation"].default_value = sat
        nt.links.new(col, hs.inputs["Color"]); col = hs.outputs["Color"]
    if tint:
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.location = (-250, 300)
        mx.inputs["Factor"].default_value = 1.0; mx.inputs[7].default_value = (*tint, 1)
        nt.links.new(col, mx.inputs[6]); col = mx.outputs[2]
    nt.links.new(col, bs.inputs["Base Color"])
    r = it("Rough", True, 0)
    if abs(rough_mul - 1) > 1e-3:
        mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.location = (-250, 0); mm.inputs[1].default_value = rough_mul
        mm.use_clamp = True; nt.links.new(r.outputs["Color"], mm.inputs[0]); nt.links.new(mm.outputs[0], bs.inputs["Roughness"])
    else: nt.links.new(r.outputs["Color"], bs.inputs["Roughness"])
    n = it("nor_gl", True, -300)
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (-250, -300); nm.inputs["Strength"].default_value = normal
    nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if coat: bs.inputs["Coat Weight"].default_value = coat; bs.inputs["Coat Roughness"].default_value = 0.08
    if sheen: bs.inputs["Sheen Weight"].default_value = sheen; bs.inputs["Sheen Roughness"].default_value = 0.5
    m["golden_source"] = T["url"]; return m

def flat_mat(name, color, rough=0.5, metallic=0.0, transmission=0.0, ior=1.45, coat=0.0, alpha=1.0, emit=None, emit_k=None):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt, bs, out = _nodes(m)
    bs.inputs["Base Color"].default_value = (*color, 1); bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metallic; bs.inputs["Transmission Weight"].default_value = transmission
    bs.inputs["IOR"].default_value = ior
    if coat: bs.inputs["Coat Weight"].default_value = coat
    if alpha < 1: bs.inputs["Alpha"].default_value = alpha
    if emit is not None:
        c = kelvin_rgb(emit_k) if emit_k else color
        bs.inputs["Emission Color"].default_value = (*c, 1); bs.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*color, 1)
    return m

def brushed_mat(name, color, rough=0.28, aniso_scale=180.0):
    """Brushed metal: noise stretched along one axis drives a small roughness variation + bump."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt, bs, _ = _nodes(m)
    bs.inputs["Base Color"].default_value = (*color, 1); bs.inputs["Metallic"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (aniso_scale, 2, 1)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = rough - 0.08; mr.inputs["To Max"].default_value = rough + 0.08
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bs.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    m.diffuse_color = (*color, 1); return m

def paint_mat(name, color, rough=0.62):
    """Smooth emulsion paint: flat colour, very fine noise bump (no texture repeat on large walls)."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt, bs, _ = _nodes(m)
    bs.inputs["Base Color"].default_value = (*color, 1); bs.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 90.0; nz.inputs["Detail"].default_value = 4
    nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.025
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    m.diffuse_color = (*color, 1); return m

def screen_mat(name, strength):
    """Monitor / TV screen: glossy black glass over a soft gradient 'desktop' (emission)."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); nt, bs, _ = _nodes(m)
    bs.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); bs.inputs["Roughness"].default_value = 0.06; bs.inputs["Coat Weight"].default_value = 1.0
    if strength > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "LINEAR"
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(35); mp.inputs["Scale"].default_value = (1.6, 1.6, 1)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.05, 0.12, 0.28, 1); cr.color_ramp.elements[1].color = (0.35, 0.55, 0.75, 1)
        nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = strength
    return m

def materials():
    """Create (once) and return the Golden Floor material palette."""
    W = (0.93, 0.91, 0.87)
    P = dict(
        plaster=paint_mat("GF_paint_wall", (0.80, 0.775, 0.735)),
        ceiling=paint_mat("GF_paint_ceiling", (0.86, 0.85, 0.83)),
        facade=tex_mat("GF_facade_stone", "beige_wall_001", tint=(1.02, 1.0, 0.95), normal=0.8),
        concrete=tex_mat("GF_concrete", "concrete_wall_008", tint=(0.95, 0.94, 0.92)),
        wood_floor=tex_mat("GF_floor_oak", "laminate_floor_02", coat=0.15),
        parquet=tex_mat("GF_floor_parquet", "herringbone_parquet", coat=0.15),
        office_floor=tex_mat("GF_floor_office", "laminate_floor_03", tint=(1.0, 0.97, 0.93), coat=0.1),
        stone=tex_mat("GF_stone_grey", "grey_cartago_02", tint=(1.05, 1.04, 1.02), rough_mul=0.7, coat=0.2, sat=0.12),
        marble=tex_mat("GF_marble", "marble_01", rough_mul=0.45, coat=0.4),
        oak=tex_mat("GF_oak", "oak_veneer_01", coat=0.25),
        walnut=tex_mat("GF_walnut", "smoked_walnut_veneer", coat=0.3),
        fabric_grey=tex_mat("GF_fabric_grey", "poly_wool_herringbone", tint=(0.85, 0.83, 0.8), sheen=0.6),
        fabric_beige=tex_mat("GF_fabric_beige", "cotton_jersey", tint=(1.05, 1.0, 0.92), sheen=0.5),
        linen=tex_mat("GF_linen", "rough_linen", tint=(1.5, 1.38, 1.18), sheen=0.4, sat=0.25),
        rug=tex_mat("GF_rug", "poly_wool_herringbone", tint=(1.15, 1.05, 0.9), sheen=0.6, size=0.5),
        linen_dark=tex_mat("GF_linen_dark", "rough_linen", tint=(0.55, 0.5, 0.45), sheen=0.4),
        deck=tex_mat("GF_deck", "wood_floor_deck", tint=(0.95, 0.92, 0.88), sat=0.45),
        metal_dark=brushed_mat("GF_metal_dark", (0.07, 0.07, 0.075), 0.35),
        steel=brushed_mat("GF_steel", (0.62, 0.62, 0.6), 0.25),
        chrome=flat_mat("GF_chrome", (0.9, 0.9, 0.9), rough=0.05, metallic=1.0),
        brass=brushed_mat("GF_brass", (0.78, 0.6, 0.32), 0.3, 120),
        frame=flat_mat("GF_alu_frame", (0.09, 0.09, 0.095), rough=0.4, metallic=0.85),
        black=flat_mat("GF_black_matte", (0.025, 0.025, 0.027), rough=0.55),
        rubber=flat_mat("GF_rubber", (0.02, 0.02, 0.02), rough=0.8),
        mesh_black=flat_mat("GF_mesh_black", (0.03, 0.03, 0.032), rough=0.85),
        ceramic=flat_mat("GF_ceramic", (0.92, 0.92, 0.9), rough=0.08, coat=0.6),
        lacquer=flat_mat("GF_lacquer_white", W, rough=0.25, coat=0.3),
        paint_white=flat_mat("GF_paint_white", (0.88, 0.87, 0.84), rough=0.45),
        charcoal=flat_mat("GF_charcoal", (0.08, 0.085, 0.09), rough=0.4),
        sage=flat_mat("GF_paint_sage", (0.36, 0.42, 0.36), rough=0.6),
        terracotta=flat_mat("GF_terracotta", (0.45, 0.2, 0.12), rough=0.7),
        leather=flat_mat("GF_leather_cognac", (0.32, 0.14, 0.06), rough=0.35, coat=0.2),
        glass=flat_mat("GF_glass", (0.96, 0.98, 0.98), rough=0.0, transmission=1.0, ior=1.5),
        glass_tint=flat_mat("GF_glass_tint", (0.75, 0.82, 0.83), rough=0.02, transmission=1.0, ior=1.5),
        frosted=flat_mat("GF_glass_frosted", (0.95, 0.96, 0.96), rough=0.35, transmission=1.0, ior=1.5),
        mirror=flat_mat("GF_mirror", (0.95, 0.95, 0.95), rough=0.0, metallic=1.0),
        screen_off=screen_mat("GF_screen_off", 0.0),
        screen_on=screen_mat("GF_screen_on", 1.2),
        whiteboard=flat_mat("GF_whiteboard", (0.95, 0.95, 0.94), rough=0.12, coat=0.8),
        paper=flat_mat("GF_paper", (0.85, 0.83, 0.78), rough=0.8),
        soil=flat_mat("GF_soil", (0.08, 0.06, 0.045), rough=0.95),
        led_res=flat_mat("GF_led_2700K", (1, 1, 1), rough=0.5, emit=6.0, emit_k=2700),
        led_bath=flat_mat("GF_led_3500K", (1, 1, 1), rough=0.5, emit=6.0, emit_k=3500),
        led_office=flat_mat("GF_led_3800K", (1, 1, 1), rough=0.5, emit=8.0, emit_k=3800),
        lampshade=flat_mat("GF_lampshade", (0.95, 0.9, 0.8), rough=0.7, transmission=0.0, emit=1.5, emit_k=2700),
        # Phase 4 (lobby / recreation / roof)
        felt=tex_mat("GF_felt", "poly_wool_herringbone", tint=(0.22, 0.42, 0.34), sheen=0.8, size=0.4, sat=1.6),
        water=flat_mat("GF_water", (0.55, 0.68, 0.7), rough=0.02, transmission=0.9, ior=1.33),
        fiberstone=paint_mat("GF_fiberstone", (0.34, 0.33, 0.31), rough=0.8),
        gym_floor=paint_mat("GF_gym_rubber", (0.11, 0.115, 0.12), rough=0.85),
    )
    return P

# ------------------------------------------------------------------ kit (local furniture frame)
def frame(rect, back, Z):
    """Return (map, W, D): map(u, v) -> (x, y); W = width along the back wall, D = depth away from it."""
    x0, y0, x1, y1 = rect
    if back in ("S", None): return (lambda u, v: (x0 + u, y0 + v)), x1 - x0, y1 - y0
    if back == "N": return (lambda u, v: (x1 - u, y1 - v)), x1 - x0, y1 - y0
    if back == "W": return (lambda u, v: (x0 + v, y1 - u)), y1 - y0, x1 - x0
    if back == "E": return (lambda u, v: (x1 - v, y0 + u)), y1 - y0, x1 - x0
    raise ValueError(back)

class Kit:
    """Accumulates bevelled parts into one bmesh with material slots; finish() creates the object."""
    def __init__(s, name, rect, back, Z, collection, props=None):
        s.name, s.Z, s.col, s.props = name, Z, collection, props or {}
        s.map, s.W, s.D = frame(rect, back, Z)
        s.bm = bmesh.new(); s.mats = []; s.smooth = {}; s.lights = []
    def light(s, kind, u, v, z, **kw):
        """Record a light at a local position (created by the floor builder): kind = point / spot / area."""
        x, y = s.map(u, v); s.lights.append(dict(kind=kind, pos=(x, y, s.Z + z), **kw))
    def world(s, u, v, z=0.0):
        x, y = s.map(u, v); return (x, y, s.Z + z)
    def _mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def _w(s, u, v, z):
        x, y = s.map(u, v); return Vector((x, y, s.Z + z))
    def _add(s, verts_w, faces_idx, mat, bev, seg, smooth):
        bm = s.bm; before = set(bm.faces)
        vs = [bm.verts.new(p) for p in verts_w]
        for f in faces_idx:
            try: bm.faces.new([vs[i] for i in f])
            except ValueError: pass
        bm.normal_update()
        edges = list({e for v in vs for e in v.link_edges})
        if bev > 0 and edges:
            bmesh.ops.bevel(bm, geom=edges, offset=bev, offset_type="OFFSET", segments=seg, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        idx = s._mi(mat)
        for f in set(bm.faces) - before:
            f.material_index = idx; f.smooth = smooth
    def hexa(s, c, mat, bev=0.003, seg=2, smooth=True):
        """c = 8 local corners (u, v, z): bottom 0-3 counter-clockwise, top 4-7 above them."""
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        vw = [s._w(*p) for p in c]
        # keep outward winding after mirroring frames
        a, b, d = vw[1] - vw[0], vw[3] - vw[0], vw[4] - vw[0]
        if a.cross(b).dot(d) < 0: faces = [tuple(reversed(f)) for f in faces]
        s._add(vw, faces, mat, bev, seg, smooth)
    def box(s, u0, v0, z0, u1, v1, z1, mat, bev=0.003, seg=2, smooth=True):
        u0, u1 = min(u0, u1), max(u0, u1); v0, v1 = min(v0, v1), max(v0, v1); z0, z1 = min(z0, z1), max(z0, z1)
        bev = min(bev, (u1 - u0) * 0.45, (v1 - v0) * 0.45, (z1 - z0) * 0.45)
        s.hexa([(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0), (u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)],
               mat, bev, seg, smooth)
    def rbox(s, cu, cv, z0, L, Wd, h, ang, mat, bev=0.003, seg=2):
        """Box rotated by ang (rad) about z, centred at (cu, cv)."""
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(-L/2, -Wd/2), (L/2, -Wd/2), (L/2, Wd/2), (-L/2, Wd/2)]
        q = [(cu + x*ca - y*sa, cv + x*sa + y*ca) for x, y in pts]
        s.hexa([(*q[i], z0) for i in range(4)] + [(*q[i], z0 + h) for i in range(4)], mat, bev, seg)
    def cyl(s, cu, cv, z0, r, h, mat, seg=24, axis="z", bev=0.0, r2=None, smooth=True):
        """Cylinder (or cone if r2) of length h starting at (cu, cv, z0) along axis z / u / v."""
        r2 = r if r2 is None else r2
        ring0, ring1 = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
            if axis == "z": ring0.append((cu + r*ca, cv + r*sa, z0)); ring1.append((cu + r2*ca, cv + r2*sa, z0 + h))
            elif axis == "u": ring0.append((cu, cv + r*ca, z0 + r*sa)); ring1.append((cu + h, cv + r2*ca, z0 + r2*sa))
            else: ring0.append((cu + r*ca, cv, z0 + r*sa)); ring1.append((cu + r2*ca, cv + h, z0 + r2*sa))
        vw = [s._w(*p) for p in ring0 + ring1]
        faces = [tuple(range(seg - 1, -1, -1)), tuple(range(seg, 2*seg))] + [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
        c0 = sum(vw[:seg], Vector()) / seg; c1 = sum(vw[seg:], Vector()) / seg
        n = Vector((vw[1] - vw[0]).cross(vw[seg] - vw[0]))
        if n.dot((vw[0] + vw[1]) / 2 - c0) < 0: faces = [tuple(reversed(f)) for f in faces]
        s._add(vw, faces, mat, bev, 2, smooth)
    def prism(s, poly, z0, z1, mat, bev=0.002, seg=2):
        n = len(poly); vw = [s._w(u, v, z0) for u, v in poly] + [s._w(u, v, z1) for u, v in poly]
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        a, b = vw[1] - vw[0], vw[2] - vw[1]
        if a.cross(b).z < 0: faces = [tuple(reversed(f)) for f in faces]
        s._add(vw, faces, mat, bev, seg, True)
    def finish(s, sharp_deg=32):
        if not s.bm.faces: s.bm.free(); return None
        bmesh.ops.recalc_face_normals(s.bm, faces=list(s.bm.faces))
        uv = s.bm.loops.layers.uv.new("UVMap")
        for f in s.bm.faces:
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                co = l.vert.co
                l[uv].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
        me = bpy.data.meshes.new(s.name); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        try: me.set_sharp_from_angle(angle=math.radians(sharp_deg))
        except AttributeError: pass
        ob = bpy.data.objects.new(s.name, me); s.col.objects.link(ob)
        for k, v in s.props.items(): ob[k] = v
        return ob

# ------------------------------------------------------------------ helpers for existing (graybox) meshes
def metre_uv(me):
    """Add / overwrite a box-projected metre UV map on an existing mesh (world-space verts, object at origin)."""
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            l[uv].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
    bm.to_mesh(me); bm.free()

def collection(path):
    """Nested collection from 'A/B/C' under the scene root."""
    parent = bpy.context.scene.collection
    for name in path.split("/"):
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
        if c.name not in [x.name for x in parent.children]: parent.children.link(c)
        parent = c
    return parent
