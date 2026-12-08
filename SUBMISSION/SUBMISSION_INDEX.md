# SUBMISSION – Danh mục file nộp

**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907 – **Môn:** CMU-SE 403

| File | Nội dung | Nguồn trong repo |
|---|---|---|
| `NGUYENTHEHUY_29211158907.docx/.pdf` | Bản xuất kiến trúc theo bố cục Architecture Studio: drivers, 12 view (Dynamic/Static/Physical), catalog, mappings, traceability matrix | `architecture-studio/IMRS.asproj`, `tools/build_main_docx.py` |
| `L1_NGUYENTHEHUY_8907.docx/.pdf` | Lab 1 – Architectural drivers, System Context | `LAB1/LAB1_REPORT.md` |
| `L2_NGUYENTHEHUY_8907.docx/.pdf` | Lab 2 – Static & dynamic views | `LAB2/LAB2_DIAGRAMS.md` |
| `L3_NGUYENTHEHUY_8907.docx/.pdf` | Lab 3 – Ghi âm bất đồng bộ (message queue) + ADR-0005 | `LAB3/LAB3_DYNAMIC.md`, `adr/` |
| `L4_NGUYENTHEHUY_8907.docx/.pdf` | Lab 4 – RAG + context pack + ADR-0001, ADR-0002 | `LAB4/`, `context-pack.md`, `adr/` |
| `L5_NGUYENTHEHUY_8907.docx/.pdf` | Lab 5 – C4, LLM Serving, dynamic batching + ADR-0003 | `LAB5/`, `adr/` |
| `L6_NGUYENTHEHUY_8907.docx/.pdf` | Lab 6 – ATAM cho CAAN, guardrails + ADR-0004 | `LAB6/`, `adr/` |
| `L7_NGUYENTHEHUY_8907.docx/.pdf` | Lab 7 – LLMOps, drift, Docs-as-Code + AI log | `LAB7/`, `AI_LOG.md` |
| `docs_SAD.docx/.pdf` | Software Architecture Document (arc42) | `docs/SAD.md` |
| `IMRS_MASTER_REPORT_LAB1_TO_LAB7.docx/.pdf` | Ghép toàn bộ Lab 1–7, ADR và AI log | `SUBMISSION/MASTER_COVER.md` + các file trên |

## Sinh lại

```powershell
python tools/render_puml.py        # PlantUML -> png/svg (cần Internet)
python architecture-studio/build_imrs.py
python tools/build_main_docx.py    # báo cáo chính
python tools/build_submission.py   # các file còn lại (cần Microsoft Word)
powershell -File tools/word_finalize.ps1 SUBMISSION/NGUYENTHEHUY_29211158907.docx
```
