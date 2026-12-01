"""AI phân tích ảnh nền phòng -> các mặt phẳng đặt đồ + tỉ lệ px/cm.

Chạy server cho Level Build:  python roomsort/.forge/ai_room.py serve [thư mục gốc] [cổng]
  -> phục vụ file tĩnh (thay cho http.server) + POST /analyze cùng cổng (mặc định 8123, gốc = thư mục hiện tại).
Thử 1 ảnh từ dòng lệnh:              python .forge/ai_room.py <ảnh.jpg> [out.json]
Key Gemini đọc từ biến môi trường hoặc %APPDATA%/agent-sprite-forge/config.json (không bao giờ in ra).
"""
import base64, json, os, sys, urllib.request, urllib.error
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

# Bản miễn phí: 20 lần/ngày cho MỖI model -> hết lượt model này thì tự sang model kế tiếp.
MODELS = [m for m in os.environ.get("ROOM_AI_MODELS", "gemini-3.5-flash,gemini-3.7-flash,gemini-3.8-flash,gemini-3.5-flash-lite").split(",") if m]
MODEL = MODELS[0]
TYPES = ["floor", "rug", "bed", "sofa", "table", "shelf", "chair", "wall_base"]
PROMPT = """You are laying out a cozy "tidy the messy room" puzzle game. The image is a hand-painted room in a fixed 3/4 isometric view.
Find every VISIBLE horizontal surface where small household objects could realistically rest, and return polygons for them.

Surface types (use exactly these): floor, rug, bed, sofa, table, shelf, chair, wall_base.
- floor: visible floor (wood, tatami, tiles). Exclude areas covered by furniture or rugs.
- rug: rugs / carpets / mats lying on the floor.
- bed, sofa, chair: the TOP sitting/lying area only.
- table: top faces of tables, desks, counters, dressers, nightstands, cabinets.
- shelf: open shelves and window sills at reachable height. NOT the tops of wall-mounted / tall cabinets, range hoods or fridges.
- wall_base: a thin strip (about 40px tall) along the floor where it meets a wall, where a broom could lean.
Never include walls, windows, doors, curtains, ceilings, pictures, lamps or the FRONT/SIDE faces of furniture.
Polygons must hug the surface edges tightly (6-16 points each), coordinates normalized 0-1000 as [x, y] with y going down.

Also give a size reference: pick ONE common object with a known real size (bed length ~200cm, single bed width ~100cm, door height ~200cm,
dining/desk table height ~75cm, tatami mat 180x90cm, floor tile ~60cm...). Return the two end points of a straight line along that dimension
in the image and its real length in cm.

Return ONLY JSON: {"surfaces":[{"type":"floor","polygon":[[x,y],...]}], "scale":{"object":"...","line":[[x1,y1],[x2,y2]],"cm":200}}"""


def api_key():
    p = os.path.join(os.environ.get("APPDATA", ""), "agent-sprite-forge", "config.json")
    c = json.load(open(p, encoding="utf-8-sig")) if os.path.exists(p) else {}
    k = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY") or c.get("GOOGLE_API_KEY") or c.get("GEMINI_API_KEY")
    if not k:
        raise RuntimeError("Chưa cấu hình GEMINI_API_KEY")
    return k


def ask_json(parts, temperature=0.2):
    """Gọi Gemini, trả (dict JSON, model). 429 = hết lượt model -> thử model sau; JSON hỏng -> hỏi lại 1 lần."""
    body = json.dumps({"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}}).encode()
    last = None
    for m in MODELS:
        for _ in range(2):
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", data=body,
                                         headers={"x-goog-api-key": api_key(), "content-type": "application/json"})
            try:
                txt = json.load(urllib.request.urlopen(req, timeout=180))["candidates"][0]["content"]["parts"][-1]["text"]
                return json.loads(txt[txt.find("{"): txt.rfind("}") + 1]), m
            except urllib.error.HTTPError as e:
                last = f"Gemini {e.code} ({m}): {e.read()[:200].decode(errors='replace')}"
                if e.code in (429, 404, 500, 503): break  # hết lượt / quá tải / không có model -> model sau
                raise RuntimeError(last)
            except (ValueError, KeyError) as e:
                last = f"Gemini trả dữ liệu hỏng ({m}): {e}"
    raise RuntimeError("Hết lượt AI miễn phí hôm nay cho mọi model (20 lần/ngày/model). " + (last or ""))


def analyze(jpeg: bytes, mime="image/jpeg"):
    out, model = ask_json([{"inline_data": {"mime_type": mime, "data": base64.b64encode(jpeg).decode()}}, {"text": PROMPT}])
    # chỉ giữ dữ liệu hợp lệ (dữ liệu từ model là không tin cậy)
    surf = [{"type": s["type"], "polygon": [[float(x), float(y)] for x, y in s["polygon"]]}
            for s in out.get("surfaces", []) if s.get("type") in TYPES and len(s.get("polygon", [])) >= 3]
    sc = out.get("scale") or {}
    try:
        (x1, y1), (x2, y2) = sc["line"]; scale = {"object": str(sc.get("object", ""))[:40], "line": [[float(x1), float(y1)], [float(x2), float(y2)]], "cm": float(sc["cm"])}
    except Exception:
        scale = None
    return {"model": model, "surfaces": surf, "scale": scale}


class H(SimpleHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "content-type")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_POST(self):
        try:
            n = int(self.headers.get("content-length", 0))
            if self.path != "/analyze" or not 0 < n < 20_000_000:
                raise ValueError("bad request")
            res, code = analyze(self.rfile.read(n), self.headers.get("content-type", "image/jpeg")), 200
        except Exception as e:
            res, code = {"error": str(e)}, 500
        b = json.dumps(res).encode()
        self.send_response(code); self._cors(); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b)


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        root = sys.argv[2] if len(sys.argv) > 2 else "."; port = int(sys.argv[3]) if len(sys.argv) > 3 else 8123
        print(f"Serving {root} at http://127.0.0.1:{port}/  AI: POST /analyze (model {MODEL})", flush=True)
        ThreadingHTTPServer(("127.0.0.1", port), partial(H, directory=root)).serve_forever()
    else:
        res = analyze(open(sys.argv[1], "rb").read())
        s = json.dumps(res, ensure_ascii=False)
        open(sys.argv[2], "w", encoding="utf8").write(s) if len(sys.argv) > 2 else print(s)
