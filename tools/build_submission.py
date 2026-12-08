"""Sinh SUBMISSION/*.docx + .pdf từ các file Markdown của repo (Markdown -> HTML -> Word COM).
Chạy: python tools/build_submission.py   (cần Microsoft Word trên Windows)
Báo cáo chính NGUYENTHEHUY_29211158907.docx do tools/build_main_docx.py sinh riêng."""
import re
import subprocess
from pathlib import Path

import markdown
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "SUBMISSION"
SV = "NGUYENTHEHUY_8907"
ADR = sorted((ROOT / "adr").glob("*.md"))
DOCS = {  # tên file -> các Markdown ghép theo thứ tự
    f"L1_{SV}": ["LAB1/LAB1_REPORT.md"],
    f"L2_{SV}": ["LAB2/LAB2_DIAGRAMS.md"],
    f"L3_{SV}": ["LAB3/LAB3_DYNAMIC.md", ADR[4]],
    f"L4_{SV}": ["LAB4/LAB4_RAG_DESIGN.md", "context-pack.md", *ADR[:2]],
    f"L5_{SV}": ["LAB5/LAB5_C4_SERVING.md", ADR[2]],
    f"L6_{SV}": ["LAB6/LAB6_EVALUATION_REPORT.md", ADR[3]],
    f"L7_{SV}": ["LAB7/LAB7_REPORT.md", "AI_LOG.md"],
    "docs_SAD": ["docs/SAD.md"],
    "IMRS_MASTER_REPORT_LAB1_TO_LAB7": ["SUBMISSION/MASTER_COVER.md", *(f"LAB{i}/{n}" for i, n in enumerate(
        ["LAB1_REPORT.md", "LAB2_DIAGRAMS.md", "LAB3_DYNAMIC.md", "LAB4_RAG_DESIGN.md", "LAB5_C4_SERVING.md",
         "LAB6_EVALUATION_REPORT.md", "LAB7_REPORT.md"], 1)), *ADR, "AI_LOG.md"],
}
CSS = """body{font-family:'Times New Roman';font-size:13pt;color:#000}
h1,h2,h3,h4{font-family:'Times New Roman';color:#000}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #000;padding:3pt;font-size:13pt;vertical-align:top}
th{background:#D9D9D9}pre{background:#F2F2F2;font-family:Consolas;font-size:10pt}code{font-family:Consolas;font-size:11pt}
p.cap{text-align:center;font-style:italic}"""
MAX_W, MAX_H = 600, 820  # px ở 96 dpi ~ 15,9 x 21,7 cm


def img(m, base):
    alt, src = m.group(1), m.group(2)
    p = (base / src).resolve()
    with Image.open(p) as im:
        w, h = im.size
    k = min(1, MAX_W / w, MAX_H / h)
    return (f'<p style="text-align:center"><img src="{p.as_uri()}" width="{int(w * k)}" height="{int(h * k)}" alt="{alt}"></p>'
            f'<p class="cap">{alt}</p>')


def to_html(md_path):
    base = md_path.parent
    text = md_path.read_text(encoding="utf-8")
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+\.png)\)", lambda m: img(m, base), text)
    html = markdown.markdown(text, extensions=["extra", "sane_lists"])
    return re.sub(r'<a href="(?!https?:)[^"]*">(.*?)</a>', r"\1", html)  # link nội bộ repo -> chữ thường


def main():
    OUT.mkdir(exist_ok=True)
    htmls = []
    for name, parts in DOCS.items():
        # phần ghép thêm (ADR, context pack, AI log) lùi một cấp heading để nằm dưới báo cáo chính trong mục lục
        html = [to_html(ROOT / p) if i == 0 else re.sub(r"<(/?)h([1-5])", lambda m: f"<{m[1]}h{int(m[2]) + 1}", to_html(ROOT / p))
                for i, p in enumerate(parts)]
        body = "\n<br style='page-break-before:always'>\n".join(html)
        body = body.replace("<h2", "<p><b>Mục lục</b></p><p>TOCPLACEHOLDER</p>\n<h2", 1)
        f = OUT / f"{name}.html"
        f.write_text(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
        htmls.append(str(f))
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "tools" / "word_finalize.ps1"), *htmls], check=True)
    for f in htmls:
        Path(f).unlink()
    missing = [n for n in DOCS for ext in (".docx", ".pdf") if not (OUT / f"{n}{ext}").exists()]
    assert not missing, missing
    print("OK", len(DOCS), "docx + pdf")


if __name__ == "__main__":
    main()
