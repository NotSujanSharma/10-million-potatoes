"""Fetches what the deep fryer borrows from Poly Haven (polyhaven.com, CC0): a scanned propane bottle. python3 tools/deepfryer_get.py [folder]"""
import json, os, sys, urllib.request
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/fryer-assets"); HOST = "https://dl.polyhaven.org/"
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=60).read()
q = json.loads(get("https://api.polyhaven.com/files/propane_tank"))["gltf"]["2k"]["gltf"]; n = 0
for path, url in [("propane_tank.gltf", q["url"])] + [(k, v["url"]) for k, v in q["include"].items()]:
    assert url.startswith(HOST) and ".." not in path; p = os.path.join(OUT, "propane_tank", path); n += 1
    if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(get(url))
print(n, "files in", OUT)
