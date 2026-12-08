"""Sinh LAB5/capacity_estimation.xlsx: bảng ước lượng năng lực có công thức Excel (không ghi số tính sẵn)."""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

OUT = Path(__file__).resolve().parents[1] / "LAB5" / "capacity_estimation.xlsx"
wb = Workbook()
ws = wb.active
ws.title = "Capacity"
bold = Font(name="Times New Roman", bold=True, size=12)
norm = Font(name="Times New Roman", size=12)
head = PatternFill("solid", fgColor="BFBFBF")
inp = PatternFill("solid", fgColor="F2F2F2")
thin = Side(style="thin", color="808080")
box = Border(left=thin, right=thin, top=thin, bottom=thin)

ws["A1"] = "IMRS – Ước lượng năng lực LLM Serving Gateway (Lab 5) – số liệu GIẢ ĐỊNH"
ws["A1"].font = Font(name="Times New Roman", bold=True, size=14)

params = [  # (nhãn, giá trị, đơn vị, ghi chú)
    ("Số bác sĩ đồng thời (QA-01)", 100, "người", "Lab 1"),
    ("Chu kỳ hỏi của mỗi bác sĩ", 30, "giây", "Giả định giờ cao điểm"),
    ("λ – tốc độ đến", "=B3/B4", "req/s", "= số bác sĩ / chu kỳ"),
    ("S1 – thời gian xử lý lô 1 (prefill + token đầu)", 0.40, "giây", "Giả định, RTX 4090, prompt khoảng 1.500 token"),
    ("α – chi phí tăng thêm cho mỗi yêu cầu trong lô", 0.15, "", "Giả định"),
    ("Thời gian truy xuất RAG (p95)", 0.30, "giây", "QA-01: retrieval p95 ≤ 300 ms"),
    ("MAX_WAIT_TIME", 0.05, "giây", "ADR-0003"),
    ("Mục tiêu TTFT p95", 2.0, "giây", "QA-01"),
]
ws["A2"], ws["B2"], ws["C2"], ws["D2"] = "Tham số", "Giá trị", "Đơn vị", "Nguồn / ghi chú"
for i, (lbl, val, unit, note) in enumerate(params, start=3):
    ws.cell(i, 1, lbl), ws.cell(i, 2, val), ws.cell(i, 3, unit), ws.cell(i, 4, note)
    ws.cell(i, 2).fill = inp
LAM, S1, ALPHA, RET, WAIT, TARGET = "$B$5", "$B$6", "$B$7", "$B$8", "$B$9", "$B$10"

hdr_row = 13
headers = ["Kích thước lô b", "S(b) = S1·(1+α(b−1)) (s)", "μ(b) = b/S(b) (req/s)", "ρ = λ/μ",
           "Đáp ứng tải? (ρ < 1)", "Wq ≈ ρ·S/(2(1−ρ)) (s)", "TTFT ước lượng (s)", "Đạt QA-01?"]
ws.cell(hdr_row - 1, 1, "Bảng 2 – Năng lực theo kích thước lô (công thức Excel)").font = bold
for c, h in enumerate(headers, start=1):
    ws.cell(hdr_row, c, h)
for r, b in enumerate((1, 4, 8), start=hdr_row + 1):
    ws.cell(r, 1, b)
    ws.cell(r, 2, f"={S1}*(1+{ALPHA}*(A{r}-1))")
    ws.cell(r, 3, f"=A{r}/B{r}")
    ws.cell(r, 4, f"={LAM}/C{r}")
    ws.cell(r, 5, f'=IF(D{r}<1,"Có","Không – hàng đợi tăng vô hạn")')
    ws.cell(r, 6, f'=IF(D{r}<1,D{r}*B{r}/(2*(1-D{r})),"∞")')
    ws.cell(r, 7, f'=IF(D{r}<1,{RET}+{WAIT}+F{r}+B{r},"∞")')
    ws.cell(r, 8, f'=IF(D{r}<1,IF(G{r}<={TARGET},"ĐẠT","KHÔNG ĐẠT"),"KHÔNG ĐẠT")')

sens = hdr_row + 6
ws.cell(sens - 1, 1, "Bảng 3 – Độ nhạy theo MAX_WAIT_TIME (b = 8)").font = bold
for c, h in enumerate(["MAX_WAIT_TIME (s)", "TTFT ước lượng (s)", "Nhận xét"], start=1):
    ws.cell(sens, c, h)
notes = {0.001: "Lô hầu như không kịp gom khi tải thấp; ở cao điểm hàng đợi tự gom lô",
         0.05: "Cấu hình chọn (ADR-0003)",
         0.5: "Cộng thẳng 0,5 s vào TTFT của yêu cầu đến khi hàng đợi rỗng"}
for r, (w, note) in enumerate(notes.items(), start=sens + 1):
    ws.cell(r, 1, w)
    ws.cell(r, 2, f"={RET}+A{r}+F{hdr_row + 3}+B{hdr_row + 3}")
    ws.cell(r, 3, note)

ws.cell(sens + 5, 1, "Kiểm tra tay: b = 4 → S = 0,40·1,45 = 0,58 s; μ = 4/0,58 = 6,90 req/s; ρ = 3,33/6,90 = 0,48.").font = norm
ws.cell(sens + 6, 1, "b = 1 → S = 0,40 s; μ = 2,5 req/s; ρ = 3,33/2,5 = 1,33 > 1 → không đáp ứng.").font = norm

for row in ws.iter_rows(min_row=2, max_row=sens + 4):
    for cell in row:
        if cell.value is not None:
            cell.font = bold if cell.row in (2, hdr_row, sens) else norm
            cell.border = box
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            if cell.row in (2, hdr_row, sens):
                cell.fill = head
for col, w in zip("ABCDEFGH", (46, 22, 20, 30, 24, 22, 18, 14)):
    ws.column_dimensions[col].width = w
for r in range(hdr_row + 1, hdr_row + 4):
    for c in (2, 3, 4, 6, 7):
        ws.cell(r, c).number_format = "0.000"
for r in range(sens + 1, sens + 4):
    ws.cell(r, 2).number_format = "0.000"
OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print("OK", OUT)
