# Background launcher for render_golden.py (GPU OptiX, ~5-10 s per preview on an RTX 4070):
#   blender.exe -b blender/master/ai_green_tower_v3_golden.blend --python scripts/render_golden_bg.py -- [preview|final] [view ...]
# No view names = every view in render_golden.V.
import bpy, sys
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
preset = args[0] if args and args[0] in ("preview", "final") else "preview"
views = [a for a in args if a not in ("preview", "final")] or None
for t in ("OPTIX", "CUDA"):
    try:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = t; p.get_devices()
        for d in p.devices: d.use = d.type == t
        break
    except Exception as e: print("device", t, e)
g = {"__name__": "__main__", "VIEWS": views, "PRESET": preset}
exec(open(r"C:\video\素材\ai-office-building\scripts\render_golden.py", encoding="utf-8").read(), g)
