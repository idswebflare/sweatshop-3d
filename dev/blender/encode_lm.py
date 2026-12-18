"""Denoise baked irradiance (.npy, float, row0=bottom) and pack day (R) / night (G) into an 8-bit WebP, sqrt encoded with max M."""
import sys, numpy as np, cv2
M = 4.5
def load(p):
    a = np.load(p).astype(np.float32)
    return a.mean(2)
def denoise(L, sigma):
    m = (L > 1e-5).astype(np.float32)
    k = int(sigma * 3) * 2 + 1
    num = cv2.GaussianBlur(L * m, (k, k), sigma); den = cv2.GaussianBlur(m, (k, k), sigma)
    out = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0)
    out = np.where(m > 0, out, 0)
    # grow islands into empty space so bilinear filtering never reads black
    filled = out.copy(); fm = m.copy()
    for _ in range(12):
        dil = cv2.dilate(filled, np.ones((3, 3), np.uint8)); dm = cv2.dilate(fm, np.ones((3, 3), np.uint8))
        filled = np.where(fm > 0, filled, dil); fm = dm
    return filled
def enc(L):
    return np.clip(np.sqrt(np.clip(L, 0, None) / M), 0, 1)
name, sigma = sys.argv[1], float(sys.argv[2])
NG = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
base = '/home/claude/blend/out/' + name
d = denoise(load(base + '_d.npy'), sigma)
try: n = denoise(load(base + '_n.npy'), sigma)
except FileNotFoundError: n = d
if n.shape != d.shape: n = cv2.resize(n, (d.shape[1], d.shape[0]))
img = np.zeros(d.shape + (3,), np.float32)
img[:, :, 2] = enc(d); img[:, :, 1] = enc(n * NG)   # BGR: R=day, G=night
img = np.flipud(img)
cv2.imwrite(base + '_lm.webp', (img * 255 + .5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
prev = np.flipud(np.hstack([enc(d), enc(n)])) * 255
cv2.imwrite(base + '_prev.jpg', cv2.resize(prev.astype(np.uint8), None, fx=.5, fy=.5))
print(name, 'day p50 %.2f night p50 %.2f' % (np.median(d[d > 0]), np.median(n[n > 0])))
