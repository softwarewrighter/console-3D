# /// script
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""Draw the model's named 3D points, projected through a view's camera, on an image.
  uv run scripts/landmark_fit/marks.py image.jpg camera.json out.jpg scripts/landmark_fit/<model>
"""
import sys, json, cv2, numpy as np
sys.path.insert(0, sys.argv[0].rsplit('/', 1)[0]); sys.path.insert(0, sys.argv[4])
from cam import project
from points import MODEL
img, camf, out = sys.argv[1:4]
c = json.load(open(camf)); im = cv2.imread(img)
names = list(MODEL); uv = project(np.array([MODEL[n] for n in names]), c['position'], c['target'], c['up'], c['fov_vertical_deg'], c['shift'])
for n, (u, v) in zip(names, uv):
    cv2.circle(im, (int(u), int(v)), 6, (0, 255, 255), 2)
    cv2.putText(im, n, (int(u) + 7, int(v) - 5), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 255, 255), 1, cv2.LINE_AA)
cv2.imwrite(out, im)
