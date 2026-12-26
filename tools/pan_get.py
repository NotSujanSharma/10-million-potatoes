"""Fetches what the frying pan borrows from Poly Haven (polyhaven.com, CC0): a scanned ring of stones, burned ground, oak bark, rust. python3 tools/pan_get.py [folder]"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/pan-assets"); HOST = "https://dl.polyhaven.org/"; jobs = []
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=60).read()
def files(a): return json.loads(get("https://api.polyhaven.com/files/" + a))
def want(url, path): assert url.startswith(HOST) and ".." not in path; jobs.append((url, OUT + "/" + path))
q = files("stone_fire_pit")["gltf"]["2k"]["gltf"]; want(q["url"], "stone_fire_pit/stone_fire_pit.gltf"); [want(v["url"], "stone_fire_pit/" + k) for k, v in q["include"].items()]
for a in ("burned_ground_01", "jolcham_oak_bark_01", "rusty_metal_04"): d = files(a); [want(d[m]["1k"]["jpg"]["url"], "%s/%s.jpg" % (a, m)) for m in ("Diffuse", "nor_gl", "Rough", "Displacement")]
def one(j):
    if not os.path.exists(j[1]): os.makedirs(os.path.dirname(j[1]), exist_ok=True); open(j[1], "wb").write(get(j[0]))
with ThreadPoolExecutor(8) as t: list(t.map(one, jobs))
print(len(jobs), "files in", OUT)
