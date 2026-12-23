# /// script
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""Photo/render alignment probes: edge overlay (photo edges red, model edges cyan) and 50% blend."""
import sys, cv2, numpy as np
photo, model, out = sys.argv[1:4]
p = cv2.imread(photo); m = cv2.imread(model)
m = cv2.resize(m, (p.shape[1], p.shape[0]))
def edges(img):
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    return cv2.Canny(g, 40, 120)
ep, em = edges(p), edges(m)
base = (cv2.cvtColor(cv2.cvtColor(p, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) * .35).astype(np.uint8)
ov = base.copy()
ov[ep > 0] = (40, 40, 255)
ov[em > 0] = (255, 220, 0)
ov[(ep > 0) & (cv2.dilate(em, np.ones((3, 3))) > 0)] = (255, 255, 255)
blend = cv2.addWeighted(p, .5, m, .5, 0)
cv2.imwrite(out, np.hstack([ov, blend]))
# Chamfer-style agreement: share of photo edges within 4 px of a model edge, and vice versa.
dm = cv2.distanceTransform(255 - em, cv2.DIST_L2, 3); dp = cv2.distanceTransform(255 - ep, cv2.DIST_L2, 3)
print(f"photo edges matched {np.mean(dm[ep > 0] < 4):.0%}, model edges matched {np.mean(dp[em > 0] < 4):.0%}")
