# ADR-0004: Guardrails cho hệ đa tác nhân CAAN

- **Trạng thái:** Accepted
- **Ngày:** 2026-11-16
- **Người quyết định:** Nguyễn Thế Huy
- **Liên quan:** QA-06, QA-02, QA-01, BC-03, BC-04, ADR-0002, ADR-0003

## Context

Đánh giá ATAM ở Lab 6 tìm ra bốn kịch bản (H, H) trong CAAN: lặp vô hạn khi công cụ lỗi (SC-1), Indirect Prompt Injection qua tài liệu RAG (SC-2), mã do DataAnalysisAgent sinh ra chạy trong tiến trình máy chủ (SC-3), và SchedulingAgent tự ghi lịch không có bác sĩ duyệt (SC-4). Risk theme chung là mọi kiểm soát đang giao cho LLM: điều kiện dừng, quyền gọi công cụ, việc phân biệt dữ liệu với lệnh. GPU dùng chung với hỏi đáp RAG (TC-02, QA-01), dữ liệu là bệnh án (BC-04), và bệnh viện cần chứng minh được trách nhiệm trước kỳ đánh giá chuẩn (BC-03).

## Decision

Đặt các guardrail **ngoài LLM**, ở mã điều phối và hạ tầng:

1. **Execution Governor** (máy trạng thái trong mã) bao quanh OrchestratorAgent, với `MAX_GOVERNOR_LOOPS = 5`, `TOKEN_BUDGET = 8000`, timeout cứng 60 s/tác vụ, thử lại công cụ tối đa 2 lần có backoff.
2. **Human-in-the-loop bắt buộc** cho mọi công cụ ghi (`schedule.book`, `record.update`). Agent chỉ tạo đề xuất; governor chỉ thực hiện sau khi bác sĩ bấm Xác nhận và ghi `approved_by` vào audit.
3. **Docker sandbox** cho DataAnalysisAgent: `--network none`, `--read-only`, `--tmpfs /tmp:noexec`, `--cap-drop ALL`, `--security-opt no-new-privileges`, user 65534, 256 MB, 0,5 CPU, `--pids-limit 64`, timeout 30 s.
4. **Least privilege** qua Tool Gateway: allow-list công cụ theo từng agent, kiểm tham số bằng JSON schema; chỉ governor có quyền ghi.
5. **Cô lập trạng thái**: khóa Redis `task:<patient_id>:<session_id>:<task_id>`, ACL theo tiền tố, TTL 1 giờ.
6. **Dữ liệu không tin cậy**: tài liệu RAG và kết quả công cụ được bọc riêng trong prompt, không bao giờ nối vào system prompt; có dấu hiệu chỉ dẫn lạ thì đánh dấu ngữ cảnh nhiễm và ghi audit.
7. **AuditLogger**: ghi mọi bước (agent, công cụ, tham số đã che PII, token, kết quả, người duyệt) vào bảng `agent_audit`.

## Alternatives

- **Chỉ dùng system prompt và hướng dẫn an toàn.** Đề xuất của AI cho SC-4. Bị loại vì prompt chỉ giảm xác suất, không bảo đảm; Indirect Prompt Injection có thể ghi đè chính chỉ dẫn đó.
- **LLM-as-judge**: một LLM thứ hai kiểm duyệt mọi lời gọi công cụ. Bị loại làm biện pháp chính, vì judge cũng đọc cùng ngữ cảnh nhiễm, và còn chiếm thêm GPU đang thiếu (TC-02). Có thể thêm sau như một lớp phụ.
- **Bỏ hẳn DataAnalysisAgent và các công cụ ghi.** An toàn nhất nhưng mất phần lớn giá trị của CAAN. Bị loại; thay vào đó giữ công cụ ghi dưới dạng đề xuất cần phê duyệt.
- **Sandbox bằng gVisor/Firecracker.** Cô lập mạnh hơn Docker thường, nhưng thêm thành phần vận hành mới khi đội chỉ có 4 tháng (BC-02). Docker với các cờ hạn chế ở trên đủ cho mã thống kê không cần mạng; xem lại ở giai đoạn 2.

## Consequences

### Tích cực

- Bốn kịch bản (H, H) có biện pháp mà mô hình không thể vượt qua; đã kiểm chứng bằng `LAB6/scripts/simulate_execution_governor.py` (5 kịch bản, có `assert`).
- Tác vụ lỗi bị cắt sớm nên không chiếm GPU của hỏi đáp RAG (QA-01).
- Có bằng chứng truy vết đầy đủ cho kỳ đánh giá chuẩn (BC-03).

### Tiêu cực (sinh viên tự phân tích)

- Bác sĩ phải bấm duyệt nhiều hơn. Nếu màn hình phê duyệt sơ sài, bác sĩ sẽ duyệt theo thói quen và Human-in-the-loop chỉ còn là hình thức. Cần thiết kế màn hình hiện rõ khác biệt và đo tỉ lệ duyệt dưới 2 giây.
- `MAX_GOVERNOR_LOOPS = 5` và `TOKEN_BUDGET = 8000` là sensitivity point: tác vụ tóm tắt bệnh án dài hợp lệ có thể bị cắt (kịch bản S3 trong mô phỏng). Cần theo dõi tỉ lệ `HALTED` theo loại tác vụ và chỉnh từng loại thay vì nâng giới hạn chung.
- Mỗi lần chạy sandbox tốn thêm khoảng 1–2 s khởi động container, nên thống kê nhỏ chậm hơn.
- Bộ phát hiện chỉ dẫn lạ dựa trên mẫu sẽ bỏ sót biến thể mới và đánh dấu nhầm tài liệu hợp lệ. Nó chỉ là tín hiệu audit; an toàn thật sự vẫn đến từ việc công cụ ghi luôn cần người duyệt.
- Thêm Tool Gateway, governor và bảng audit làm tăng khối lượng mã và kiểm thử của CAAN.
