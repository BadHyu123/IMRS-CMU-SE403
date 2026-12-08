# Context pack – IMRS (dùng làm ngữ cảnh khi hỏi AI, tối đa 1 trang)

**Hệ thống.** Intelligent Medical Record System (IMRS) của một bệnh viện: bác sĩ tải bệnh án PDF/ảnh, hệ thống trích xuất thực thể y khoa (NER), che PII, và trả lời câu hỏi về phác đồ điều trị bằng RAG có trích dẫn. Ghi âm khám bệnh được chuyển văn bản bất đồng bộ (Lab 3).

**Người dùng.** Bác sĩ (E-01), bệnh nhân là chủ thể dữ liệu (E-02), quản trị viên CNTT (E-03). LLM là dịch vụ nội bộ (E-04).

**Ràng buộc (Lab 1).**

- TC-01 on-premise trên cụm máy chủ nội bộ; TC-02 chỉ 1 GPU RTX 4090 24 GB; TC-03 không có luồng dữ liệu ra Internet; TC-04 chỉ mô hình mã nguồn mở tự triển khai.
- BC-01 ngân sách ≤ 15.000 USD; BC-02 hoàn thành và kiểm thử lâm sàng trong 4 tháng; BC-03 kịp kỳ đánh giá chuẩn quốc tế; BC-04 tuân thủ luật dữ liệu y tế (Nghị định 13/2023/NĐ-CP).

**Kịch bản chất lượng (Lab 1, Lab 3) – không tự đặt số mới.**

- QA-01 Performance: 100 bác sĩ đồng thời; TTFT p95 ≤ 2,0 s, p99 ≤ 3,0 s; retrieval p95 ≤ 300 ms; ≥ 15 token/s; 0% timeout > 10 s.
- QA-02 Security: 0% rò rỉ PII; chặn 100% bộ ≥ 200 mẫu SQLi/Prompt Injection; phát hiện ≤ 1 s, cảnh báo ≤ 60 s; false positive ≤ 2%.
- QA-03 Availability: phát hiện LLM lỗi ≤ 3 s, chuyển mô hình dự phòng CPU ≤ 5 s; ≤ 1% yêu cầu lỗi khi chuyển; sẵn sàng ≥ 99,5%/tháng.
- QA-04 Ghi âm bất đồng bộ: time-to-acknowledge p95 ≤ 200 ms; 0 công việc mất; retry ≤ 3 rồi DLQ.

**Thành phần đã có (Lab 2–3).** WebUIController, SpeechInterface, RecordParser, PIIRedactor, QueryOrchestrator, RelationalDBConnector, VectorDBConnector, PostgreSQL 16, Qdrant, Embedding Service, LLM Inference Server, Fallback LLM (CPU), RabbitMQ, TranscriptionWorker.

**Dữ liệu RAG.** Khoảng 5.000 tài liệu phác đồ (khoảng 100.000 chunk 512 token); mỗi chunk có `department_id`, `allowed_roles`, `embed_model`. Bác sĩ chỉ được thấy phác đồ của khoa mình và phác đồ dùng chung (`COMMON`).

**Yêu cầu khi trả lời.** Không đề xuất dịch vụ đám mây; không đưa PII vào prompt ví dụ; mọi số liệu hiệu năng phải truy về QA-01…QA-04; nêu rõ giả định.
