"""AI đo cỡ thật cho mọi item, ghi vào index.html giữa 2 dấu AI_CM (cm cạnh dài nhất của hình, game dùng trực tiếp).

AI cho rộng × cao (cm) của THÂN CHÍNH như trong hình (bỏ tay cầm, dây, cuống, lá rời). Cỡ hình được chọn sao cho
diện tích phần đặc của hình khớp diện tích thân thật -> nồi có tay cầm dài không bị nhỏ hơn bó rau (mắt nhìn theo khối, không theo cạnh dài).

Chạy lại khi thêm asset:  python roomsort/.forge/ai_sizes.py   (từ D:/Project/RoomSort, cần key Gemini như ai_room.py)
"""
import base64, io, json, os, re, sys, time, urllib.error, urllib.request
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from ai_room import ask_json  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
ITEMS = os.path.join(ROOT, "assets", "items")
PROMPT = """These are game sprites of everyday household objects, numbered. Names: {names}
For EACH number estimate the real-world WIDTH and HEIGHT in centimeters of the object's MAIN BODY exactly as it appears in the picture
(the on-screen horizontal and vertical extent of the body), EXCLUDING thin protrusions: pot/pan handles, cords, straps, stems, loose leaves, ears.
Examples: saucepan body 20x14, stock pot 28x24, wok 36x12, microwave 48x30, apple 8x8, mug 9x10, bunch of leafy greens 14x28,
cabbage 20x18, smartphone 7x15, glasses 14x5, backpack 30x42, sweater lying spread 55x60, teddy bear 22x28, broom 12x120.
Judge what the object really is from the picture and its name; be consistent across items.
Return ONLY JSON: {{"1": [w, h], "2": [w, h], ...}}"""


def sheet(files):
    S = 220
    im = Image.new("RGB", (S * 5, S * ((len(files) + 4) // 5)), (235, 235, 235)); g = ImageDraw.Draw(im)
    for i, f in enumerate(files):
        sp = Image.open(os.path.join(ITEMS, f)).convert("RGBA"); sp.thumbnail((S - 30, S - 30))
        x, y = i % 5 * S, i // 5 * S
        im.paste(sp, (x + (S - sp.width) // 2, y + 24 + (S - 30 - sp.height) // 2), sp); g.text((x + 6, y + 4), str(i + 1), fill=(200, 0, 0))
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); return b.getvalue()


def ask(files):
    names = ", ".join(f"{i + 1}={f[:-4]}" for i, f in enumerate(files))
    out, _ = ask_json([{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(sheet(files)).decode()}},
                       {"text": PROMPT.format(names=names)}], temperature=0.1)
    res = {}
    for k, v in out.items():
        if not (k.isdigit() and 0 < int(k) <= len(files)): continue
        try: w, h = float(v[0]), float(v[1])
        except Exception: continue
        if 1 <= w <= 250 and 1 <= h <= 250: res[files[int(k) - 1][:-4]] = longest_cm(files[int(k) - 1], w, h)
    return res


def longest_cm(f, w, h):
    """Diện tích phần đặc của hình (px²) = diện tích thân thật (w·h·0.8 cm², thân bo tròn) -> px/cm -> cạnh dài nhất của hình (cm)."""
    a = Image.open(os.path.join(ITEMS, f)).convert("RGBA").getchannel("A")
    area = sum(a.histogram()[65:]) or 1
    pxcm = (area / (w * h * 0.8)) ** 0.5
    return round(max(a.size) / pxcm, 1)


if __name__ == "__main__":
    # mặt sau (_back) dùng chung số với mặt trước
    files = sorted(f for f in os.listdir(ITEMS) if f.endswith(".png") and not f.endswith("_back.png"))
    cm = {}
    for i in range(0, len(files), 40):
        cm.update(ask(files[i:i + 40])); print(f"{min(i + 40, len(files))}/{len(files)}", flush=True)
    cm = {re.sub(r"_front$", "", k): v for k, v in cm.items()}
    p = os.path.join(ROOT, "index.html"); s = open(p, encoding="utf8").read()
    line = "const AI_CM = " + json.dumps(cm, separators=(",", ":")) + ";"
    s, n = re.subn(r"// <AI_CM>\n.*?\n// </AI_CM>", lambda m: f"// <AI_CM>\n{line}\n// </AI_CM>", s, flags=re.S)
    assert n == 1, "thiếu dấu AI_CM trong index.html"
    open(p, "w", encoding="utf8").write(s); print("ghi", len(cm), "món vào index.html")
