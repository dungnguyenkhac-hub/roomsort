# Đóng gói index.html + assets thành 1 file HTML tự chứa (ảnh nhúng base64) để gửi dev test.
import re, base64, io, os, sys
from PIL import Image
root = sys.argv[1]; out = sys.argv[2]
html = open(os.path.join(root, "index.html"), encoding="utf8").read()

def data_uri(path, max_px=None):
    im = Image.open(path); buf = io.BytesIO()
    if max_px and max(im.size) > max_px: im.thumbnail((max_px, max_px), Image.LANCZOS)
    if path.lower().endswith((".jpg", ".jpeg")):
        im.convert("RGB").save(buf, "JPEG", quality=85, optimize=True); mime = "image/jpeg"
    else:
        im.save(buf, "WEBP", quality=88, method=6); mime = "image/webp"
    return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode()

# 0) nền pack: bgOptions dựng đường dẫn từ tên -> bảng tra nhúng sẵn
ptpl = "src: `assets/bg/pack/${n}.jpg`"
assert html.count(ptpl) == 1
pack = {f[:-4]: data_uri(os.path.join(root, "assets/bg/pack", f)) for f in sorted(os.listdir(os.path.join(root, "assets/bg/pack"))) if f.endswith(".jpg")}
html = html.replace(ptpl, "src: BG_SRC[n]").replace("const BG_PACK = ", "const BG_SRC = {" + ",".join(f'"{k}":"{v}"' for k, v in pack.items()) + "};" + chr(10) + "const BG_PACK = ", 1)
# 1) mọi đường dẫn assets/... viết thẳng trong file (UI, nền)
for ref in sorted(set(re.findall(r"assets/(?:ui|bg)/[A-Za-z0-9_.-]+", html))):
    html = html.replace(ref, data_uri(os.path.join(root, ref)))
# 2) ảnh món: srcOf dựng đường dẫn từ tên → thay bằng bảng tra nhúng sẵn
items = {f[:-4]: data_uri(os.path.join(root, "assets/items", f), 400) for f in sorted(os.listdir(os.path.join(root, "assets/items"))) if f.endswith(".png")}
tpl = "const srcOf = (f) => CUSTOM_SRC[f] || `assets/items/${f}.png`;"
assert html.count(tpl) == 1
table = "const ITEM_SRC = {" + ",".join(f'"{k}":"{v}"' for k, v in items.items()) + "};\n"
html = html.replace(tpl, table + "const srcOf = (f) => CUSTOM_SRC[f] || ITEM_SRC[f];")
assert "assets/" not in html.replace("ITEM_SRC", ""), [m for m in re.findall(r"assets/[^\"')` ]+", html)][:5]
open(out, "w", encoding="utf8").write(html)
print(f"{out}: {os.path.getsize(out)/1e6:.1f} MB, {len(items)} items")
