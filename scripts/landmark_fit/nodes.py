# /// script
# dependencies = ["trimesh", "numpy", "scipy"]
# ///
import sys, trimesh, numpy as np
s = trimesh.load(sys.argv[1], force='scene')
for name in s.graph.nodes_geometry:
    T, g = s.graph[name]
    m = s.geometry[g].copy(); m.apply_transform(T)
    lo, hi = m.bounds
    # glTF Y-up -> Blender Z-up: (x, y, z) -> (x, -z, y)
    lo2 = np.array([lo[0], -hi[2], lo[1]]); hi2 = np.array([hi[0], -lo[2], hi[1]])
    print(f"{name[:48]:48s} " + " ".join(f"{a:+.3f}" for a in lo2) + "  |  " + " ".join(f"{a:+.3f}" for a in hi2))
