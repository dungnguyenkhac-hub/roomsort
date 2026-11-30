# Mở rộng nền phòng thành 1182x1280: thu phòng cao 900 đặt sát đáy, kéo 2 bên bằng cách "trượt" 1 cột mép ảnh theo
# đường phối cảnh của tường (giữ liền chân tường, mép tủ, viền sàn), thêm dải tường 380px trên cùng.
# ponytail: toạ độ/độ dốc/cột nguồn đo tay cho từng ảnh; ảnh mới cần đo lại.
import numpy as np
from PIL import Image
W, H, TOP = 1182, 1280, 380
ROOMS = {  # toạ độ theo ảnh gốc. src: cột nguồn mỗi bên; fix: thay hàng [y0,y1) của cột nguồn bằng hàng [y2,..) hoặc màu tường
    "kitchen": dict(KL=0.55, KR=0.50, srcL=3, srcR=1180, corner=(536, 544),
        fixR=[(225, 1000, "wallR")],                         # tủ lạnh chạm mép phải -> thay bằng tường
        ML=60, wallL=(470, 525, 20, 60), wallR=(1120, 1175, 20, 200)),
    "living_room": dict(KL=0.45, KR=0.55, srcL=3, srcR=1180, corner=(540, 550),
        rugFrom=870, MR=300,                                        # góc thảm chạm mép: phần sáng dưới hàng này -> màu gỗ
        wallL=(3, 25, 100, 300), wallR=(700, 1100, 20, 100)),
    "japanese_room": dict(KL=0.55, KR=0.50, srcL=3, srcR=1180, corner=(672, 716),
        MR=230, ML=10, FM=1000, wallL=(580, 650, 200, 280), wallR=(760, 820, 150, 250)),
}
def build(name, cfg):
    im = Image.open(f"assets/bg/{name}.jpg").convert("RGB"); s = (H - TOP) / im.height
    room = np.asarray(im.resize((round(im.width * s), H - TOP), Image.LANCZOS)).astype(np.float32)
    orig = np.asarray(im).astype(np.float32); rw = room.shape[1]; X0 = (W - rw) // 2; X1 = X0 + rw
    med = lambda p: np.median(orig[p[2]:p[3], p[0]:p[1]].reshape(-1, 3), 0)
    wall = {"wallL": med(cfg["wallL"]), "wallR": med(cfg["wallR"])}
    c = np.zeros((H, W, 3), np.float32); c[TOP:, X0:X1] = room
    for side in "LR":
        B = cfg.get("B", 48)                              # lặp cả dải B cột vân thật thay vì kéo 1 cột (hết sọc/méo)
        e = min(rw - 1, round(cfg["src" + side] * s)); idx = range(e, e + B) if side == "L" else range(e - B + 1, e + 1)
        band = room[:, list(idx)].copy()
        for f in cfg.get("fix" + side, []):
            a, b = round(f[0] * s), round(f[1] * s); band[a:b] = wall[f[2]]
        if "rugFrom" in cfg:
            y0 = round(cfg["rugFrom"] * s); seg = band[y0:]; L = seg @ np.array([.299, .587, .114])
            seg[L > 100] = np.median(seg[L < 95], 0)
        K = cfg["K" + side]; edge = band[:, 0 if side == "L" else -1]
        far = np.abs(edge - wall["wall" + side]).sum(1) > 60; run = np.convolve(far, np.ones(25), "same") >= 25
        fs = int(np.argmax(run[round(300 * s):])) + round(300 * s)          # hàng bắt đầu sàn ở cột mép
        M = round(cfg.get("M" + side, 10) * s); FM = round(cfg.get("FM", 9999) * s)  # sàn sát chân tường / mép đáy dính đồ -> kéo cột
        xs = np.arange(X0) if side == "L" else np.arange(X1, W); dist = (X0 - xs) if side == "L" else (xs - (X1 - 1))
        for x_, d in zip(xs, dist):                       # (x,y) <- dải nguồn dịch n*B cột, hàng lệch K*n*B theo phối cảnh
            n = -(-d // B); j = (x_ + n * B - X0) if side == "L" else (x_ - n * B - (X1 - B))
            ry = np.arange(H - TOP) - K * n * B; ok = ry >= 0
            r0 = np.arange(H - TOP) - K * d; edge = band[:, 0 if side == "L" else -1]   # tường: kéo cột mép (phẳng, không méo)
            v = np.where((r0 >= 0)[:, None], edge[np.clip(np.round(r0), 0, None).astype(int)], edge[0])
            fl = ((r0 >= fs + M) & (r0 < FM))[:, None] & ok[:, None]                          # sàn: vân thật từ dải B cột
            c[TOP:, x_] = np.where(fl, band[np.clip(np.round(ry), 0, None).astype(int), j], v)
            if "T" + side in cfg:                        # sàn: dịch theo trục còn lại (song song tường đối diện) -> ván/chiếu nối liền
                T = round(cfg["T" + side] * s); Ko = cfg["KR" if side == "L" else "KL"]
                m = -(-d // T); xs_ = x_ + m * T if side == "L" else x_ - m * T
                sy = np.arange(H - TOP) + Ko * m * T; good = (r0 >= fs + 4) & (sy < H - TOP - 1)
                c[TOP:, x_][good] = room[np.round(sy[good]).astype(int), xs_ - X0]
    from scipy.ndimage import median_filter            # xoá chấm lẻ/vết nối dải ở phần mở rộng
    for a, b in ((0, X0), (X1, W)): c[TOP:, a:b] = median_filter(c[TOP:, a:b], size=(5, 5, 1))
    # dải tường trên: 2 mảng màu theo góc phòng, mờ dần vào mép trên ảnh; đồ vật chạm mép thì cắt gọn
    ca, cb = round(X0 + cfg["corner"][0] * s), round(X0 + cfg["corner"][1] * s)
    Lc = np.median(c[TOP:TOP + 40, :X0 + 20].reshape(-1, 3), 0) if False else wall["wallL"]; Rc = wall["wallR"]
    flat = np.where((np.arange(W) < (ca + cb) / 2)[:, None], Lc, Rc).astype(np.float32)
    if cb - ca > 4: flat[ca:cb] = c[TOP + 2, ca:cb]       # cột gỗ ở góc: kéo thẳng lên
    else: flat[ca - 1:ca + 2] = np.minimum(Lc, Rc) * 0.9
    topr = c[TOP]; near = (np.abs(topr - flat).sum(1) < 45)[:, None]
    fade = (np.clip((np.arange(TOP) - (TOP - 90)) / 90, 0, 1) ** 1.5)[:, None, None]
    c[:TOP] = np.where(near[None], flat[None] * (1 - fade) + topr[None] * fade, flat[None])
    Image.fromarray(c.clip(0, 255).astype(np.uint8)).save(f"assets/bg/{name}_v3.jpg", quality=90)
    return X0, s
if __name__ == "__main__":
    for n, cfg in ROOMS.items(): print(n, build(n, cfg))
