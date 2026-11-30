# Mở rộng ảnh "góc học tập" thành 1182x1280: thu phòng cao 900 đặt đáy, kéo tường/sàn 2 bên theo đường phối cảnh,
# thêm dải tường 380px trên cùng, đổi tường hồng -> trắng, sàn hồng -> nâu. ponytail: toạ độ/độ dốc đo tay cho ảnh này.
import sys, numpy as np
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
W, H, TOP = 1182, 1280, 380; KL, KR = 0.61, 0.60          # độ dốc chân tường trái/phải (đo từ ảnh)
im = Image.open(SRC).convert("RGB"); s = (H - TOP) / im.height
room = np.asarray(im.resize((round(im.width * s), H - TOP), Image.LANCZOS)).astype(np.float32)
rw = room.shape[1]; X0 = (W - rw) // 2; X1 = X0 + rw
c = np.zeros((H, W, 3), np.float32); c[TOP:, X0:X1] = room
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
get = lambda x, y: room[np.clip(np.round(y - TOP).astype(int), 0, room.shape[0] - 1), np.clip(np.round(x - X0).astype(int), 0, rw - 1)]
cv = lambda xo, yo: (X0 + xo * s, TOP + yo * s)
(lx, ly), (rx, ry) = cv(20, 1220), cv(1150, 1101)          # mép trên chân tường
bL = ly - KL * (xs - lx); bR = ry + KR * (xs - rx)
cut = 30 * s                                                # bắt đầu nhân bản từ trên chân tường một chút
edgeL = np.median(room[:, 2:10], 1); edgeR = np.median(room[:, rw - 10:rw - 2], 1)
capL = int(ly - KL * (X0 - lx) - cut - TOP) - 6; capR = int(ry + KR * (X1 - rx) - cut - TOP) - 6
for m, edge, line, cap in [(xs < X0, edgeL, bL - cut, capL), (xs >= X1, edgeR, bR - cut, capR)]:
    wall = m & (ys < line) & (ys >= TOP); c[wall] = edge[np.minimum((ys[wall] - TOP).astype(int), cap)]
PL = int(90 * s); m = (xs < X0) & (ys >= bL - cut); sx = X0 + np.mod(xs - X0, PL); c[m] = get(sx[m], (ys - KL * (sx - xs))[m])
PR = int(180 * s); m = (xs >= X1) & (ys >= bR - cut); sx = X1 - PR + np.mod(xs - X1, PR); c[m] = get(sx[m], (ys + KR * (sx - xs))[m])
corner = X0 + 690 * s; ci = int(corner); Lc = edgeL[:60].mean(0); Rc = edgeR[:60].mean(0)
flat = np.where((np.arange(W) < corner)[:, None], Lc, Rc).astype(np.float32); flat[ci - 1:ci + 2] = np.minimum(Lc, Rc) * 0.9
topr = c[TOP]; near = (np.abs(topr - flat).sum(1) < 40)[:, None]
fade = (np.clip((np.arange(TOP) - (TOP - 90)) / 90, 0, 1) ** 1.5)[:, None, None]
c[:TOP] = np.where(near[None], flat[None] * (1 - fade) + topr[None] * fade, flat[None])
# ---- đổi màu mềm (không ngưỡng cứng để khỏi loang lổ)
cl = lambda v: np.clip(v, 0, 1); lumw = np.array([.299, .587, .114])
def hsl(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; mx = c.max(2); mn = c.min(2)
    return np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360, (mx - mn) / np.maximum(mx, 1), c @ lumw
hue, sat, L = hsl(c)
floor = ys > np.maximum(bL, bR) + 16
prot = np.zeros((H, W), bool)                                # đồ nội thất đứng trên sàn: chỉ đổi màu chỗ hồng đậm như sàn
for xo0, yo0, xo1, yo1 in [(640, 640, 1000, 1190), (290, 820, 570, 1190), (95, 950, 435, 1280)]:
    (a0, b0), (a1, b1) = cv(xo0, yo0), cv(xo1, yo1); prot |= (xs >= a0) & (xs <= a1) & (ys >= b0) & (ys <= b1)
from scipy import ndimage
smin = 0.17 + 0.08 * ndimage.gaussian_filter(prot.astype(np.float32), 12)   # mép vùng bảo vệ mềm, không lộ khung
wf = floor * cl((hue - 6) / 4) * cl((30 - hue) / 4) * cl((0.44 - sat) / 0.06) * cl((sat - smin) / 0.04) * cl((L - 90) / 30)
Lf = np.array([236, 192, 168.]) @ lumw
c = c * (1 - wf[..., None]) + (np.array([170, 118, 80.]) * (L / Lf)[..., None]) * wf[..., None]
hue, sat, L = hsl(c)
pink = cl((hue + 20) / 10) * cl((40 - hue) / 10) + cl((hue - 330) / 10)   # tông hồng/cam nhạt
band = (ys > np.maximum(bL, bR) - 30 * s) & (ys <= np.maximum(bL, bR) + 18)   # dải chân tường: cho phép độ bão hoà cao hơn
ww = cl((np.where(band, 0.34, 0.24) - sat) / 0.08) * cl((L - 110) / 40) * (1 - wf) * np.maximum(pink, cl((0.12 - sat) / 0.05))
neutral = L[..., None] * np.array([1.012, 0.998, 0.975])
c = c * (1 - 0.85 * ww[..., None]) + neutral * 0.85 * ww[..., None] + 4 * ww[..., None]
Image.fromarray(c.clip(0, 255).astype(np.uint8)).save(OUT, quality=90)
