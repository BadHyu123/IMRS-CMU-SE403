# LAB 7 – AI-Assisted Architecture Documentation: SAD (arc42), LLMOps và Docs-as-Code

**Hệ thống:** Intelligent Medical Record System (IMRS)  
**Môn học:** CMU-SE 403 – Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)  
**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907

## 1. Nhiệm vụ 1 – Khung SAD theo arc42 và ma trận truy vết

Hồ sơ kiến trúc: [`docs/SAD.md`](../docs/SAD.md). Bảng dưới cho biết mỗi mục arc42 lấy nội dung từ lab nào.

| Mục arc42 | Nguồn chính |
|---|---|
| 1. Introduction and Goals | Lab 1 (UC-01…03, QA-01…03), Lab 3 (UC-04, QA-04), Lab 4 (QA-05), Lab 6 (UC-05, QA-06), Lab 7 (QA-07) |
| 2. Architecture Constraints | Lab 1 (TC-01…04, BC-01…04) |
| 3. System Scope and Context | Lab 1 `system_context`, Lab 5 `c4_level1_context` |
| 4. Solution Strategy | ADR-0001…0004, Lab 2 (phân lớp) |
| 5. Building Block View | Lab 5 C4 L2/L3, Lab 2 Layered/Class/Data Model |
| 6. Runtime View | Lab 3 `sequence_async`, Lab 4 `rag_sequence`, Lab 5 `sequence_circuit_breaker` |
| 7. Deployment View | Lab 5 `deployment_view` |
| 8. Cross-cutting Concepts | PII (Lab 1–4), phân quyền (Lab 4), quan sát (Lab 5), LLMOps và Docs-as-Code (Lab 7) |
| 9. Architecture Decisions | `adr/0001`…`0005` |
| 10. Quality Requirements | Ma trận truy vết ASR → ADR → Component → Diagram |
| 11. Risks and Technical Debt | Rủi ro từ ADR (phần hệ quả tiêu cực) và ATAM Lab 6 |
| 12. Glossary | Thuật ngữ dùng xuyên suốt |

Ma trận truy vết ở mục 10.1 của SAD cho thấy cả 7 ASR đều có component chịu trách nhiệm và sơ đồ minh họa. Hai ASR (QA-03, QA-04) chưa có ADR riêng; điều này được ghi thành nợ tài liệu TD-01 thay vì bỏ qua.

## 2. Nhiệm vụ 2 – Quy trình Nháp – Kiểm – Sửa

1. **Nháp.** AI dựng khung 12 mục và điền nội dung từ các báo cáo Lab 1–6 được đưa vào. Mỗi chỗ AI không chắc được đánh dấu `[CẦN BỔ SUNG]`.
2. **Kiểm.** Sinh viên đối chiếu từng con số và tên thành phần với tệp gốc. Trong lúc làm việc, mỗi chỗ đã kiểm được đánh dấu bằng chú thích HTML `<!-- SV đã kiểm: nguồn ... -->`.
3. **Sửa.** Các lỗi tìm thấy trong bản nháp (chi tiết ở AI_LOG L7-02, L7-03):
   - AI ghi "TTFT ≤ 1,5 s" trong khi QA-01 là p95 ≤ 2,0 s; sửa theo Lab 1.
   - AI gọi engine dự phòng là "chạy trên GPU thứ hai", trái TC-02; sửa thành CPU trên App node.
   - AI đặt ngưỡng drift chỉ theo p-value; bổ sung điều kiện D > 0,15 sau khi chạy K-S cho thấy với mẫu lớn p gần như luôn nhỏ.
   - AI liệt kê ADR-0003 với `MAX_BATCH_SIZE = 4`; sửa thành 8 theo ADR.

Sau khi hoàn tất, toàn bộ `[CẦN BỔ SUNG]` và chú thích `<!-- SV ... -->` được xóa khỏi bản phát hành. Lệnh `grep -rn "CẦN BỔ SUNG" docs/` không trả về kết quả nào.

**Executive Summary** dài khoảng 595 từ (giới hạn 650), viết cho Ban Giám đốc. Bảng so sánh phong cách viết cho hai đối tượng nằm ở Phụ lục B của SAD.

## 3. Nhiệm vụ 3 – Khung nhìn vận hành LLMOps

![LLMOps lifecycle](diagrams/llmops_lifecycle.png)

Mã nguồn: [`diagrams/llmops_lifecycle.puml`](diagrams/llmops_lifecycle.puml) (C4-PlantUML, Container view).

Kiểm tra theo danh sách C4:

| Tiêu chí | Đạt |
|---|---|
| Có tiêu đề nêu phạm vi và loại sơ đồ | ✔ |
| Mỗi phần tử có tên, công nghệ, mô tả trách nhiệm | ✔ |
| Mỗi quan hệ có nhãn hành động | ✔ |
| Có legend (`SHOW_LEGEND()`), kể cả kiểu đường `gate` và `rollback` | ✔ |
| Ranh giới hệ thống rõ; đầu vào duy nhất từ bên ngoài là ổ đĩa đã quét (TC-03) | ✔ |
| Không trộn cấp độ: không có class hay bảng trong Container view | ✔ |

Các quy tắc vận hành (Registry, ngưỡng Golden Set, ngưỡng telemetry, rollback, phê duyệt của con người) được mô tả ở SAD mục 8.4 và đưa vào bộ driver dưới dạng QA-07.

**Data drift.** [`scripts/simulate_ks_drift.py`](scripts/simulate_ks_drift.py) cài kiểm định K-S hai mẫu chỉ bằng thư viện chuẩn, vì máy chủ trong mạng air-gapped không cài được scipy từ Internet. Kết quả (đưa vào Phụ lục A của SAD):

```text
Tuần 1 – vận hành bình thường                        d_stat = 0.0464  p_value = 0.0856  -> ổn định
Tuần 2 – thêm 300 phác đồ nhi khoa mới               d_stat = 0.1202  p_value = 9.18e-10  -> ổn định
Tuần 3 – đổi mô hình embedding nhưng quên re-index   d_stat = 0.5633  p_value = 4.93e-209  -> DRIFT: cảnh báo + chặn canary
```

## 4. Nhiệm vụ 4 – Docs-as-Code

| Tệp | Vai trò |
|---|---|
| [`.markdownlint.jsonc`](../.markdownlint.jsonc) | Tắt MD013 (độ dài dòng), cho phép `<br>` trong bảng, cho phép tiêu đề trùng ở các mục khác nhau |
| [`.markdownlintignore`](../.markdownlintignore), [`.markdownlint-cli2.jsonc`](../.markdownlint-cli2.jsonc) | Bỏ qua `SUBMISSION/` (bản Word/PDF) và `architecture-studio/` |
| [`.github/workflows/docs-check.yml`](../.github/workflows/docs-check.yml) | Trên mỗi pull request: markdownlint, kiểm tra mỗi ADR đủ 4 mục, quét chuỗi giống khóa bí mật, chạy `tests/` (4 script mô phỏng và kiểm tra liên kết tương đối) |

Để kiểm chứng CI, [pull request #1](https://github.com/BadHyu123/IMRS-CMU-SE403/pull/1) thêm ADR-0005 (chọn message broker cho Lab 3). Commit đầu là bản nháp chưa có mục `## Consequences`, nên job [đỏ ở bước kiểm tra ADR](https://github.com/BadHyu123/IMRS-CMU-SE403/actions/runs/48038404212) với thông báo `thiếu mục '## Consequences'`. Sau khi bổ sung mục còn thiếu, job [chuyển xanh](https://github.com/BadHyu123/IMRS-CMU-SE403/actions/runs/48038565076). Hai đường dẫn này cũng nằm trong `LINK_GITHUB.txt` của hồ sơ nộp bài.

## 5. Nhiệm vụ 5 – Rà soát và nhật ký

- Rà soát thuật ngữ: thống nhất `QueryOrchestrator`, `VectorDBConnector`, `PIIRedactor`, `LLM Serving Gateway` xuyên suốt Lab 2–7. Không còn `RAGService`, `ChatService`, `VectorStore` từ các bản AI sinh.
- Liên kết: mọi liên kết trong Markdown là đường dẫn tương đối trong kho (không có `D:\...` hay `C:\...`); `tests/test_repo.py` kiểm tra tự động mọi liên kết tương đối đều trỏ tới tệp có thật.
- [`AI_LOG.md`](../AI_LOG.md): 6 mục L7-01 đến L7-06, tổng cộng 22 mục cho Lab 4–7, kèm bài phản tư tổng kết.
