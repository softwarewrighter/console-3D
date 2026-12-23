# /// script
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""Crop a region of an image, upscale it, and draw a labelled pixel grid (in original pixel units)."""
import sys, cv2
img, out = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); step = int(sys.argv[7]) if len(sys.argv) > 7 else 20
im = cv2.imread(img)[y0:y1, x0:x1]; s = max(2, 1300 // (x1 - x0))
im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
for x in range((x0 // step + 1) * step, x1, step):
    cv2.line(im, ((x - x0) * s, 0), ((x - x0) * s, im.shape[0]), (0, 255, 0) if x % 100 else (0, 0, 255), 1)
    cv2.putText(im, str(x), ((x - x0) * s + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 255, 255), 1)
for y in range((y0 // step + 1) * step, y1, step):
    cv2.line(im, (0, (y - y0) * s), (im.shape[1], (y - y0) * s), (0, 255, 0) if y % 100 else (0, 0, 255), 1)
    cv2.putText(im, str(y), (2, (y - y0) * s - 2), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 255, 255), 1)
cv2.imwrite(out, im)
