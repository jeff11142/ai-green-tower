# 用專案資料夾裡的 Poly Haven 貼圖（CC0）替程序化材質建立 PBR 節點。UV 以公尺為單位。
import bpy, os

TEX_DIR = r"C:\video\素材\ai-office-building\textures"
# 材質名 -> (貼圖前綴, 實際尺寸 m, 底色檔案後綴)
PBR = {
    "concrete":    ("plastered_wall_05", 2.0, "_light"),
    "wood":        ("oak_wood_planks", 1.2, ""),
    "wood_light":  ("oak_wood_planks", 1.2, ""),
    "grass":       ("leafy_grass", 2.0, "_green"),
    "paving":      ("square_tiles", 2.4, ""),
    "stone_floor": ("floor_tiles_04", 4.0, ""),
    "wood_floor":  ("wood_floor", 1.7, ""),
    "asphalt":     ("asphalt_02", 3.0, ""),
}

def _img(path, non_color):
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.is_data = True
    return img

def apply_pbr(m, prefix, size, diffuse_suffix=""):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    mp = nt.nodes.new("ShaderNodeMapping"); mp.location = (-700, 0)
    mp.inputs["Scale"].default_value = (1/size, 1/size, 1/size)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def tex(kind, y, non_color, suffix=""):
        p = os.path.join(TEX_DIR, "512", f"{prefix}_{kind}_512{suffix}.jpg")
        n = nt.nodes.new("ShaderNodeTexImage"); n.location = (-350, y)
        n.image = _img(p, non_color)
        nt.links.new(mp.outputs[0], n.inputs["Vector"])
        return n
    d = tex("Diffuse", 300, False, diffuse_suffix)
    nt.links.new(d.outputs["Color"], bsdf.inputs["Base Color"])
    r = tex("Rough", 0, True)
    nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    nrm = tex("nor_gl", -300, True)
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (0, -300)
    nm.inputs["Strength"].default_value = 0.8
    nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0

def apply_all():
    for name, (prefix, size, suffix) in PBR.items():
        m = bpy.data.materials.get(name)
        if m is None:
            print("missing material", name); continue
        apply_pbr(m, prefix, size, suffix)
    print("textured", len(PBR), "materials")

if __name__ == "__main__":
    apply_all()
