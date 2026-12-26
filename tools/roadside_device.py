"""What tools/roadside_*.py renders with: DEVICE=OPTIX, CUDA, HIP or ONEAPI for graphics cards, otherwise the processor (THREADS=n, all but one by default)."""
import bpy, os
def use(scene, threads=None):
    c, r, want = scene.cycles, scene.render, os.environ.get("DEVICE", "CPU").upper(); r.engine = "CYCLES"; r.threads_mode = "FIXED"; r.threads = int(threads or os.environ.get("THREADS", max(1, (os.cpu_count() or 2) - 1))); c.device = "CPU"
    if want == "CPU": return
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = want; p.refresh_devices(); on = [d for d in p.devices if d.type == want]
    if not on: raise SystemExit("Error: DEVICE=%s, but Blender finds no such card" % want)       # rather than days on the processor
    for d in p.devices: d.use = d.type == want
    c.device = "GPU"; print("DEVICE", want, [d.name for d in on], flush=True)
