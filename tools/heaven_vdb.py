"""Packs the clouds of tools/heaven_clouds.py for Blender. blender -b --factory-startup -P tools/heaven_vdb.py -- <folder> [names]"""
import sys, os, glob, json, numpy as np, openvdb as vdb
D, *names = sys.argv[sys.argv.index("--") + 1:]
for n in names or [os.path.basename(f)[:-4] for f in glob.glob(D + "/*.npy")]:
    j = json.load(open("%s/%s.json" % (D, n))); a = np.load("%s/%s.npy" % (D, n)).astype(np.float32); g = vdb.FloatGrid(0.); g.copyFromArray(a, tolerance=.002); g.name = "density"; g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True
    g.transform = vdb.createLinearTransform(j["voxel"]); g.transform.postTranslate((-j["size"][0] / 2, -j["size"][1] / 2, -j["base"])); vdb.write("%s/%s.vdb" % (D, n), grids=[g]); print("packed", n, a.shape, os.path.getsize("%s/%s.vdb" % (D, n)) >> 20, "MB", flush=True)
