"""Sinh báo cáo chính NGUYENTHEHUY_29211158907.docx theo bố cục bản xuất Architecture Studio
(File > Export Architecture Document): drivers, view theo perspective, catalog, mappings, traceability.
Dữ liệu lấy trực tiếp từ architecture-studio/build_imrs.py nên luôn khớp IMRS.asproj.
Chạy: python tools/build_main_docx.py [thư_mục_ra]  (mặc định SUBMISSION/)"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401  (giữ A4 dọc)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "architecture-studio"))
import build_imrs as B  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "SUBMISSION"
NAME = "NGUYENTHEHUY_29211158907"
FONT, SIZE, GRAY, LIGHT = "Times New Roman", 13, "D9D9D9", "F2F2F2"

# view -> sơ đồ PlantUML đã render (ảnh chính + mã nguồn)
FIG = {
    "System Context Diagram": "LAB2/diagrams/system_context",
    "C&C View": "LAB2/diagrams/cc_view",
    "Layered View": "LAB2/diagrams/layered_view",
    "Record Parser Class Diagram": "LAB2/diagrams/class_diagram",
    "Data Model": "LAB2/diagrams/data_model",
    "Database Schema": "LAB2/diagrams/database",
    "Audio Upload Async View": "LAB3/diagrams/cc_view",
    "RAG Pipeline View": "LAB4/diagrams/rag_flowchart",
    "LLM Serving View": "LAB5/diagrams/c4_level3_component",
    "CAAN Guardrails View": "LAB6/diagrams/caan_hardened_architecture",
    "LLMOps Lifecycle View": "LAB7/diagrams/llmops_lifecycle",
    "Physical Deployment View": "LAB5/diagrams/deployment_view",
}
EXTRA_FIG = {  # sơ đồ động bổ trợ cho cùng view
    "Audio Upload Async View": ["LAB3/diagrams/sequence_async"],
    "RAG Pipeline View": ["LAB4/diagrams/rag_sequence"],
    "LLM Serving View": ["LAB5/diagrams/c4_level2_container", "LAB5/diagrams/sequence_circuit_breaker"],
    "CAAN Guardrails View": ["LAB6/diagrams/caan_initial_architecture"],
}
EL_TYPES = {  # (perspective, chỉ số elementType) -> (tên, ý nghĩa)
    (B.STATIC, B.MODULE): ("Module", "Đơn vị mã nguồn/module"),
    (B.STATIC, B.CLASS): ("Class", "Lớp / thực thể dữ liệu"),
    (B.STATIC, B.DATASTORE): ("Data Store", "Kho dữ liệu"),
    (B.DYNAMIC, B.PROCESS): ("Process", "Tiến trình chạy độc lập"),
    (B.DYNAMIC, B.COMPONENT): ("Component", "Thành phần runtime"),
    (B.DYNAMIC, B.OBJECT): ("Object", "Tác nhân / đối tượng ngoài"),
    (B.DYNAMIC, B.DSTORE): ("Data Store", "Kho dữ liệu / hàng đợi"),
    (B.PHYSICAL, B.SERVER): ("Server", "Máy chủ vật lý"),
    (B.PHYSICAL, B.WORKSTATION): ("Workstations", "Máy trạm người dùng"),
    (B.PHYSICAL, B.DEVICE): ("Device", "Thiết bị mạng"),
}
REL_TYPES = {
    (B.STATIC, B.DEPENDS_ON): ("Depends On", "Phụ thuộc (nét đứt)"),
    (B.STATIC, B.USES): ("Uses", "Gọi / sử dụng (nét liền)"),
    (B.DYNAMIC, B.DATA_FLOW): ("Data Flow", "Đẩy dữ liệu một chiều"),
    (B.DYNAMIC, B.CALL_RETURN): ("Call-Return", "Gọi và chờ kết quả"),
    (B.DYNAMIC, B.INTERRUPT): ("Interrupt", "Ngắt"),
    (B.DYNAMIC, B.EVENT): ("Event", "Phát sự kiện / cảnh báo"),
    (B.PHYSICAL, B.NETWORK): ("Network connection", "Kết nối mạng"),
}
PERSPECTIVES = [(B.DYNAMIC, "Dynamic Perspective Diagrams"), (B.STATIC, "Static Perspective Diagrams"),
                (B.PHYSICAL, "Physical Perspective Diagrams")]


# ---------- định dạng ----------
def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"), sh.set(qn("w:color"), "auto"), sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def put(cell, text, bold=False, fill=None):
    cell.text = ""
    p = cell.paragraphs[0]
    for i, line in enumerate(str(text).split("\n")):
        if i:
            p = cell.add_paragraph()
        p.add_run(line).bold = bold
    if fill:
        shade(cell, fill)


def table(doc, cols, widths):
    t = doc.add_table(rows=0, cols=cols)
    t.style = "Table Grid"
    t.autofit = False
    t._widths = [Cm(w) for w in widths]
    return t


def row(t, *vals, bold_first=True, fill_first=GRAY, header=False):
    r = t.add_row()
    for i, (c, v) in enumerate(zip(r.cells, vals)):
        c.width = t._widths[i]
        put(c, v, bold=header or (bold_first and i == 0), fill=GRAY if header else (fill_first if i == 0 else None))
    return r


def merged_row(t, text, bold=True, fill=GRAY):
    r = t.add_row()
    for i, c in enumerate(r.cells):
        c.width = t._widths[i]
    c = r.cells[0].merge(r.cells[-1])
    put(c, text, bold=bold, fill=fill)
    return r


def picture(doc, png, caption=None, max_w=16.5, max_h=21.0):
    with Image.open(png) as im:
        w, h = im.size
    width = min(max_w, max_h * w / h)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(png), width=Cm(width))
    if caption:
        c = doc.add_paragraph(style="Caption")
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = c.add_run("Hình ")
        r.bold = r.italic = True
        field(c, "SEQ Hình \\* ARABIC", "1", bold=True)
        r = c.add_run(". ")
        r.bold = r.italic = True
        c.add_run(caption).italic = True


def field(p, instr, placeholder="", bold=False):
    for kind, text in (("begin", None), (None, instr), ("separate", None), ("text", placeholder), ("end", None)):
        r = p.add_run()
        r.bold, r.italic = bold, bold
        if kind == "text":
            r.text = text
        elif kind:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            r._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = f" {text} "
            r._r.append(it)


def setup(doc):
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(2.5), Cm(2), Cm(2), Cm(2)
    for name in ("Normal", "Title", "Caption", "Heading 1", "Heading 2", "Heading 3", "Heading 4", "Table Grid"):
        st = doc.styles[name]
        st.font.name = FONT
        st.font.color.rgb = RGBColor(0, 0, 0)
        rf = st.element.get_or_add_rPr().get_or_add_rFonts()
        for k in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):  # theme font đè lên tên font
            rf.attrib.pop(qn(f"w:{k}"), None)
        for k in ("ascii", "hAnsi", "eastAsia", "cs"):
            rf.set(qn(f"w:{k}"), FONT)
        st.font.size = Pt({"Title": 24, "Heading 1": 18, "Heading 2": 16, "Heading 3": 14}.get(name, SIZE))
    doc.styles["Normal"].paragraph_format.space_after = Pt(4)
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(fp, "PAGE", "1")


# ---------- nội dung ----------
def drivers(doc):
    doc.add_heading("Architectural Drivers Specification", 1)
    uc_title = {u["id"]: u["title"] for u in B.USE_CASES}
    w = (4.5, 12)
    doc.add_heading("Use Case Entities", 2)
    for e in B.ENTITIES:
        t = table(doc, 2, w)
        for k, v in (("ID", e["id"]), ("Title", e["title"]), ("Description", e["description"]),
                     ("Provides Assumptions", e["provideAssumptions"]), ("Requires Assumptions", e["requiresAssumptions"]),
                     ("Identified Use Cases", "\n".join(f"{u}: {uc_title[u]}" for u in e["ucs"]) or "—")):
            row(t, k, v)
        doc.add_paragraph()
    doc.add_heading("Operational Use Cases", 2)
    for u in B.USE_CASES:
        ents = ", ".join(f'{e["id"]}: {e["title"]}' for e in B.ENTITIES if u["id"] in e["ucs"])
        t = table(doc, 2, w)
        for k, v in (("ID", u["id"]), ("Title", u["title"]), ("Description", u["description"]), ("Entities Involved", ents),
                     ("Preconditions", u["preconditions"]), ("Primary Flow", u["primaryFlow"]),
                     ("Postconditions", u["postconditions"]), ("Alternate Flows", u["alternateFlows"])):
            row(t, k, v)
        doc.add_paragraph()
    doc.add_heading("Quality Attribute Scenarios", 2)
    for q in B.QAS:
        t = table(doc, 2, w)
        for k, f in (("ID", "id"), ("Title", "title"), ("Quality Attribute", "qualityAttribute"), ("Stakeholder Role", "stakeholderRole"),
                     ("Source(s) of Stimulus", "sourceOfStimulus"), ("Stimulus", "stimulus"),
                     ("Relevant Environment Conditions", "environment"), ("Architectural Elements", "architectureElements"),
                     ("System Response", "systemResponse"), ("Response Measure(s)", "responseMeasure"), ("Associated Risks", "risks")):
            row(t, k, q[f])
        doc.add_paragraph()
    for title, items in (("Technical Constraints", B.TECH), ("Business Constraints", B.BUSINESS)):
        doc.add_heading(title, 2)
        for c in items:
            t = table(doc, 2, w)
            for k, v in (("ID", c[0]), ("Title", c[1]), ("Description", B.constraint_desc(c))):
                row(t, k, v)
            doc.add_paragraph()


def label(key, groups_of, here=None):
    view, item = key
    if item is None:
        return f"(View) {view}"
    kind = "Group" if item in groups_of[view] else "Element"
    return f"({kind}) {item}" if view == here else f"({kind}) {view}/{item}"


def view_section(doc, v, groups_of):
    file, title, persp, puml, groups, els, rels, rationale = v
    doc.add_heading(title, 2)
    fig = FIG[title]
    picture(doc, ROOT / f"{fig}.png", title)
    for extra in EXTRA_FIG.get(title, []):
        picture(doc, ROOT / f"{extra}.png", f"{title} – {Path(extra).name.replace('_', ' ')}")

    doc.add_heading("Legend", 3)
    t = table(doc, 2, (5.5, 11))
    row(t, "Ký hiệu (loại)", "Ý nghĩa", header=True)
    for typ in dict.fromkeys(e[1] for e in els):
        n, m = EL_TYPES[(persp, typ)]
        row(t, f"Element: {n}", m, bold_first=False, fill_first=None)
    if groups:
        row(t, "Group", "Nhóm / ranh giới triển khai", bold_first=False, fill_first=None)
    for typ in dict.fromkeys(r[2] for r in rels):
        if isinstance(typ, tuple):
            n, m = B.CUSTOM_RELS[typ[1]][:2]
        else:
            n, m = REL_TYPES[(persp, typ)]
        row(t, f"Relationship: {n}", m, bold_first=False, fill_first=None)
    doc.add_paragraph()
    t = table(doc, 2, (3.5, 13))
    row(t, "Rationale", rationale)

    doc.add_heading("Plan UML", 3)
    t = table(doc, 1, (16.5,))
    r = t.add_row()
    c = r.cells[0]
    c.width = t._widths[0]
    shade(c, LIGHT)
    c.text = ""
    para = c.paragraphs[0]
    src = (ROOT / f"{fig}.puml").read_text(encoding="utf-8").rstrip().split("\n")
    for i, line in enumerate(src):
        run = para.add_run(line)
        run.font.name, run.font.size = "Consolas", Pt(9)
        if i < len(src) - 1:
            run.add_break()

    doc.add_heading("Element/Relationship Catalog", 3)
    members = B.puml_members(puml) if puml else {}
    t = table(doc, 3, (4.5, 2.5, 9.5))
    r = t.add_row()  # header: Element | Responsibilities (gộp cột 2–3)
    for i, c in enumerate(r.cells):
        c.width = t._widths[i]
    put(r.cells[0], "Element", True, GRAY)
    put(r.cells[1].merge(r.cells[2]), "Responsibilities", True, GRAY)
    for e in els:
        name, resp = e[0], e[-1]
        prov, req = members.get(name, ("", ""))
        r1, r2, r3 = t.add_row(), t.add_row(), t.add_row()
        for rr in (r1, r2, r3):
            for i, c in enumerate(rr.cells):
                c.width = t._widths[i]
        put(r1.cells[0].merge(r3.cells[0]), name, True, LIGHT)
        put(r1.cells[1].merge(r1.cells[2]), resp)
        put(r2.cells[1], "Provides", True), put(r2.cells[2], prov or "—")
        put(r3.cells[1], "Requires", True), put(r3.cells[2], req or "—")
    doc.add_paragraph()
    t = table(doc, 2, (6.5, 10))
    row(t, "Relationship", "Responsibilities", header=True)
    for s, tg, _, name, resp in rels:
        row(t, f"{s} [{name}] {tg}", resp, fill_first=None, bold_first=False)
    doc.add_paragraph()
    t = table(doc, 2, (6.5, 10))
    row(t, "Group", "Responsibilities", header=True)
    if groups:
        for g in groups:
            row(t, g[0], g[-1], fill_first=None, bold_first=False)
    else:
        merged_row(t, "No group catalog exists for this view", bold=False, fill=None)
    doc.add_paragraph()

    doc.add_heading("Mappings", 3)
    for hier, head in ((True, "Hierarchical"), (False, "Non-Hierarchical")):
        doc.add_heading(head, 4)
        t = table(doc, 3, (5, 5.5, 6))
        row(t, "Source", "Target", "Rationale", header=True)
        found = [(s, tg, why) for s, tg, h, why in B.MAPPINGS if s[0] == title and h == hier]
        for s, tg, why in found:
            row(t, label(s, groups_of, title), label(tg, groups_of), why, fill_first=None, bold_first=False)
        if not found:
            merged_row(t, f"No {head.lower()} mappings exist for this view", bold=False, fill=None)
        doc.add_paragraph()


def traceability(doc, groups_of, kinds):
    doc.add_heading("Traceability Matrix", 1)
    sections = (("Operational Use Cases", [(u["id"], u["title"]) for u in B.USE_CASES]),
                ("Quality Attribute Scenarios", [(q["id"], q["title"]) for q in B.QAS]),
                ("Business Constraints", [(c[0], c[1]) for c in B.BUSINESS]),
                ("Technical Constraints", [(c[0], c[1]) for c in B.TECH]))
    for head, drivers_ in sections:
        doc.add_heading(head, 2)
        t = table(doc, 2, (3.5, 13))
        for d, title in drivers_:
            merged_row(t, f"{d}: {title}")
            keys = B.ASSIGN.get(d, [])
            if not keys:
                merged_row(t, "Chưa gán phần tử kiến trúc (ràng buộc quản lý dự án, xem docs/SAD.md §2).", bold=False, fill=None)
            for view, item in keys:
                is_group = item in groups_of[view]
                row(t, "View:", view)
                row(t, "Group:" if is_group else "Element:", f"({'Group' if is_group else kinds[(view, item)]}) {item}")
                row(t, "Rationale:", f"{item} ({view}) hiện thực {d}")
        doc.add_paragraph()


def main():
    groups_of = {v[1]: {g[0] for g in v[4]} for v in B.VIEWS}
    kinds = {(v[1], e[0]): EL_TYPES[(v[2], e[1])][0] for v in B.VIEWS for e in v[5]}
    doc = Document()
    setup(doc)
    doc.add_paragraph("IMRS – Intelligent Medical Record System", style="Title")
    info = doc.add_paragraph()
    info.add_run("Môn: CMU-SE 403 – Software Architecture · Lab 1 → Lab 7\n"
                 "Sinh viên: Nguyễn Thế Huy – MSSV: 29211158907\n"
                 "Nguồn: IMRS.asproj (architecture-studio/build_imrs.py) – bố cục theo Export Architecture Document")
    doc.add_paragraph().add_run("Mục lục").bold = True
    field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u', "Nhấn F9 để cập nhật mục lục")
    doc.add_page_break()
    drivers(doc)
    for persp, head in PERSPECTIVES:
        doc.add_heading(head, 1)
        for v in B.VIEWS:
            if v[2] == persp:
                view_section(doc, v, groups_of)
    traceability(doc, groups_of, kinds)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{NAME}.docx"
    doc.save(path)
    # self-check: mỗi view có ảnh, mỗi driver xuất hiện trong ma trận
    assert all((ROOT / f"{f}.png").exists() for f in FIG.values()) and len(FIG) == len(B.VIEWS)
    text = "\n".join(p.text for p in Document(path).paragraphs)
    assert all(v[1] in text for v in B.VIEWS)
    print("OK", path)


if __name__ == "__main__":
    main()
