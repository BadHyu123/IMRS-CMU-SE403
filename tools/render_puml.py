"""Render mọi LAB*/diagrams/*.puml thành .png và .svg cạnh file nguồn.

Dùng máy chủ PlantUML công khai (không cần cài Java/Graphviz). Nếu có plantuml.jar thì có thể thay bằng:
    java -jar plantuml.jar -tpng -tsvg LAB*/diagrams/*.puml
Chạy: python tools/render_puml.py [file.puml ...]
"""
import string
import sys
import time
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = "https://www.plantuml.com/plantuml"
_B64 = string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"
_PUML = string.digits + string.ascii_uppercase + string.ascii_lowercase + "-_"
_TABLE = str.maketrans(_B64, _PUML)


def encode(text: str) -> str:
    """Mã hóa nội dung .puml theo chuẩn URL của PlantUML (deflate + base64 biến thể)."""
    import base64
    raw = zlib.compress(text.encode("utf-8"), 9)[2:-4]  # bỏ header/checksum zlib -> deflate thô
    return base64.b64encode(raw).decode().translate(_TABLE)


def render(puml: Path) -> None:
    code = encode(puml.read_text(encoding="utf-8"))
    for fmt in ("png", "svg"):
        req = urllib.request.Request(f"{SERVER}/{fmt}/{code}", headers={"User-Agent": "render-puml"})
        for attempt in range(3):  # máy chủ công khai đôi khi lỗi DNS/timeout tạm thời
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(3)
        if fmt == "svg" and b"Syntax Error" in data:
            raise SystemExit(f"Lỗi cú pháp PlantUML: {puml}")
        puml.with_suffix(f".{fmt}").write_bytes(data)
    print("OK", puml.relative_to(ROOT))


if __name__ == "__main__":
    files = [Path(f).resolve() for f in sys.argv[1:]] or sorted(ROOT.glob("LAB*/diagrams/*.puml"))
    for f in files:
        render(f)
