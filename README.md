# IMRS – CMU-SE 403 (Lab 1–7)

Hồ sơ kiến trúc cho **Intelligent Medical Record System (IMRS)**: hệ thống bệnh án thông minh chạy hoàn toàn trong mạng nội bộ bệnh viện. Hệ thống trích xuất thực thể y khoa, che PII, chuyển ghi âm thành văn bản và hỏi đáp phác đồ bằng RAG trên một GPU RTX 4090.

**Môn học:** CMU-SE 403 – Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)  
**Sinh viên:** Nguyễn Thế Huy – MSSV 29211158907

## Nội dung

| Lab | Chủ đề | Báo cáo | Sản phẩm kèm theo |
|---|---|---|---|
| 1 | Architectural drivers, 3 kịch bản ASR, System Context | [LAB1_REPORT.md](LAB1/LAB1_REPORT.md) | `LAB1/diagrams/system_context.*` |
| 2 | Layered View, Class Diagram, Data Model, C&C, Database Schema | [LAB2_DIAGRAMS.md](LAB2/LAB2_DIAGRAMS.md) | `LAB2/diagrams/*` |
| 3 | C&C runtime, Sequence bất đồng bộ (RabbitMQ, Whisper), phân tích hiệu năng | [LAB3_DYNAMIC.md](LAB3/LAB3_DYNAMIC.md) | `LAB3/diagrams/cc_view.*`, `sequence_async.*` |
| 4 | Phân hệ RAG, Pre-filter, ADR-0001/0002, PoC | [LAB4_RAG_DESIGN.md](LAB4/LAB4_RAG_DESIGN.md) | [`simulate_rag_verifier.py`](LAB4/scripts/simulate_rag_verifier.py), [context-pack.md](context-pack.md) |
| 5 | C4 L1–L3, circuit breaker, deployment, capacity, ADR-0003 | [LAB5_C4_SERVING.md](LAB5/LAB5_C4_SERVING.md) | [`capacity_estimation.xlsx`](LAB5/capacity_estimation.xlsx), [`simulate_dynamic_batching.py`](LAB5/scripts/simulate_dynamic_batching.py) |
| 6 | ATAM cho hệ đa tác nhân CAAN, guardrails, ADR-0004 | [LAB6_EVALUATION_REPORT.md](LAB6/LAB6_EVALUATION_REPORT.md) | [`sandbox/`](LAB6/sandbox/Dockerfile), [`simulate_execution_governor.py`](LAB6/scripts/simulate_execution_governor.py) |
| 7 | SAD arc42, LLMOps, Docs-as-Code | [LAB7_REPORT.md](LAB7/LAB7_REPORT.md), [docs/SAD.md](docs/SAD.md) | [`simulate_ks_drift.py`](LAB7/scripts/simulate_ks_drift.py), [`docs-check.yml`](.github/workflows/docs-check.yml) |

- Quyết định kiến trúc: [`adr/`](adr/0001-chon-vector-store.md) (0001–0004, mẫu Michael Nygard).
- Nhật ký dùng AI và phản tư: [AI_LOG.md](AI_LOG.md).
- Dự án Architecture Studio (`.asproj` + 13 view) sinh bằng script: [`architecture-studio/`](architecture-studio/HUONG_DAN_ARCHITECTURE_STUDIO.md).
- Bản Word/PDF nộp bài của từng lab: [`SUBMISSION/`](SUBMISSION/SUBMISSION_INDEX.md).

## Chạy lại

Yêu cầu Python 3.10+, không cần thư viện ngoài cho các script mô phỏng.

```bash
python LAB4/scripts/simulate_rag_verifier.py       # Pre-filter vs Post-filter, cosine
python LAB5/scripts/simulate_dynamic_batching.py   # Gom lô động, TTFT p95
python LAB6/scripts/simulate_execution_governor.py # Máy trạng thái governor
python LAB7/scripts/simulate_ks_drift.py           # Kiểm định K-S data drift
python -m unittest discover -s tests -v            # Toàn bộ kiểm thử (CI cũng chạy lệnh này)
```

Công cụ phụ trợ (`tools/`):

```bash
python tools/render_puml.py                 # render mọi LAB*/diagrams/*.puml -> .png, .svg
python tools/build_capacity_xlsx.py         # sinh LAB5/capacity_estimation.xlsx (cần openpyxl)
python architecture-studio/build_imrs.py    # sinh IMRS.asproj + views/*.asview (cần Pillow)
```

## Docs-as-Code

Mỗi pull request chạy [`docs-check.yml`](.github/workflows/docs-check.yml): markdownlint, kiểm tra ADR đủ 4 mục (Context, Decision, Alternatives, Consequences), quét chuỗi giống khóa bí mật và chạy `tests/`.
