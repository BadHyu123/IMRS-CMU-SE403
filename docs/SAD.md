# Hồ sơ Kiến trúc Phần mềm (SAD) – Intelligent Medical Record System (IMRS)

**Chuẩn trình bày:** arc42 (12 mục)  
**Môn học:** CMU-SE 403 – Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)  
**Tác giả:** Nguyễn Thế Huy – MSSV 29211158907  
**Phiên bản:** 1.0 – 2026-12-08  
**Nguồn:** tổng hợp sản phẩm Lab 1–6; mỗi khẳng định có đường dẫn tới tệp gốc trong kho mã.

## Executive Summary (dành cho Ban Giám đốc bệnh viện)

**Hệ thống làm gì.** IMRS giúp bác sĩ làm việc với bệnh án nhanh hơn. Bác sĩ tải bệnh án giấy đã chụp hoặc tệp PDF, hệ thống tự nhận ra bệnh, thuốc, liều dùng và che thông tin định danh của bệnh nhân. Bác sĩ có thể ghi âm lời khám thay vì gõ, hệ thống chuyển thành văn bản. Bác sĩ hỏi về phác đồ điều trị bằng câu hỏi thường ngày và nhận câu trả lời có trích dẫn đúng đoạn tài liệu, để tự kiểm tra trước khi dùng.

**Dữ liệu bệnh nhân ở đâu.** Toàn bộ hệ thống, kể cả mô hình trí tuệ nhân tạo, chạy trên máy chủ của bệnh viện. Không có dữ liệu nào được gửi ra Internet; tường lửa chặn mọi kết nối ra ngoài. Đây là yêu cầu của Nghị định 13/2023/NĐ-CP và cũng là điều kiện để bệnh nhân tin tưởng. Mỗi câu hỏi, mỗi tài liệu được trích dẫn và mỗi thay đổi bệnh án đều được ghi nhật ký, phục vụ trực tiếp kỳ đánh giá chuẩn quốc tế sắp tới.

**Chi phí và tiến độ.** Hệ thống dùng một card đồ họa RTX 4090 và các máy chủ sẵn có, toàn bộ phần mềm là mã nguồn mở, không có phí bản quyền hằng năm. Tổng chi phí nằm trong ngân sách 15.000 USD. Kế hoạch gồm 4 tháng, trong đó tháng cuối dành cho kiểm thử lâm sàng tại hai khoa trước khi mở rộng.

**Hệ thống đáp ứng thế nào.** Trong giờ cao điểm với 100 bác sĩ cùng dùng, chữ đầu tiên của câu trả lời xuất hiện trong khoảng 2 giây. Mô phỏng cho thấy hệ thống vẫn giữ được mức này khi số bác sĩ tăng gấp đôi. Nếu máy chủ trí tuệ nhân tạo gặp sự cố, hệ thống tự chuyển sang một mô hình dự phòng nhỏ hơn trong vòng 5 giây. Bác sĩ được báo rõ là đang ở "chế độ suy giảm", và công việc dang dở không bị mất.

**An toàn khi dùng trợ lý tự động.** Trợ lý có thể tóm tắt bệnh án, kiểm tra tương tác thuốc và đề xuất lịch tái khám. Nó **không bao giờ tự ghi** vào bệnh án hay lịch khám: mọi thay đổi phải được bác sĩ xem lại và bấm xác nhận. Các giới hạn an toàn được cài trong phần mềm và hạ tầng, không phụ thuộc vào việc mô hình "nghe lời", nên không thể bị vô hiệu hóa bằng nội dung độc chèn vào tài liệu.

**Rủi ro chính và cách xử lý.**

1. Chỉ có một card đồ họa. Sự cố phần cứng làm chất lượng câu trả lời giảm tạm thời; đã có mô hình dự phòng chạy trên máy chủ khác.
2. Câu trả lời của trí tuệ nhân tạo có thể sai. Hệ thống luôn kèm trích dẫn, trả lời "không đủ căn cứ" khi không tìm thấy tài liệu phù hợp, và mọi phiên bản mô hình mới phải qua bộ 300 câu hỏi chuẩn do bác sĩ soạn trước khi đưa vào dùng.
3. Phân quyền theo khoa phụ thuộc vào việc gắn nhãn tài liệu đúng. Quy trình nhập tài liệu có bước kiểm tra, kèm đối soát định kỳ.

**Đề nghị.** Phê duyệt triển khai thử nghiệm tại khoa Nội tim mạch và khoa Nhi trong tháng thứ tư, với bộ chỉ số theo dõi ở mục 10 làm tiêu chí mở rộng.

## 1. Introduction and Goals

### 1.1. Yêu cầu chức năng

| ID | Use case | Nguồn |
|---|---|---|
| UC-01 | Tải lên bệnh án không cấu trúc (PDF/ảnh) | [Lab 1](../LAB1/LAB1_REPORT.md) |
| UC-02 | Trích xuất thực thể y khoa (NER), che PII | [Lab 1](../LAB1/LAB1_REPORT.md) |
| UC-03 | Hỏi đáp phác đồ qua chat/giọng nói, có trích dẫn (RAG) | [Lab 1](../LAB1/LAB1_REPORT.md), [Lab 4](../LAB4/LAB4_RAG_DESIGN.md) |
| UC-04 | Tải ghi âm khám bệnh, chuyển văn bản bất đồng bộ | [Lab 3](../LAB3/LAB3_DYNAMIC.md) |
| UC-05 | Trợ lý đa tác nhân (tóm tắt, tương tác thuốc, đề xuất lịch, thống kê) có bác sĩ phê duyệt | [Lab 6](../LAB6/LAB6_EVALUATION_REPORT.md) |

### 1.2. Mục tiêu chất lượng (ASR)

| ID | Thuộc tính | Response Measure (rút gọn) | Nguồn |
|---|---|---|---|
| QA-01 | Performance | 100 bác sĩ đồng thời; TTFT p95 ≤ 2,0 s, p99 ≤ 3,0 s; retrieval p95 ≤ 300 ms; ≥ 15 token/s | Lab 1 |
| QA-02 | Security | 0% rò rỉ PII; chặn 100% bộ ≥ 200 mẫu SQLi/Prompt Injection; phát hiện ≤ 1 s, cảnh báo ≤ 60 s | Lab 1 |
| QA-03 | Availability | Phát hiện LLM lỗi ≤ 3 s; chuyển dự phòng ≤ 5 s; ≤ 1% yêu cầu lỗi khi chuyển; ≥ 99,5%/tháng | Lab 1 |
| QA-04 | Performance + Availability (ghi âm) | Time-to-acknowledge p95 ≤ 200 ms; 0 công việc mất; retry ≤ 3 rồi DLQ | Lab 3 |
| QA-05 | Security (truy xuất RAG) | 0 đoạn ngoài quyền trong ngữ cảnh; đủ min(5, số đoạn hợp lệ); ≥ 95% câu trả lời có trích dẫn | Lab 4 |
| QA-06 | Safety (đa tác nhân) | ≤ 5 vòng, ≤ 8.000 token, ≤ 60 s mỗi tác vụ; 100% thao tác ghi có phê duyệt; mã chạy trong sandbox không mạng | Lab 6 |
| QA-07 | Modifiability / Operability (LLMOps) | Mô hình mới qua Golden Set gate; rollback về N-1 ≤ 5 phút; phát hiện drift hằng tuần | Lab 7 |

### 1.3. Stakeholders

| Vai trò | Mối quan tâm chính |
|---|---|
| Bác sĩ (E-01) | Nhanh, có trích dẫn, không tự ghi dữ liệu thay mình |
| Bệnh nhân (E-02) | Dữ liệu không rời bệnh viện, chỉ người có thẩm quyền xem |
| Quản trị viên CNTT (E-03) | Vận hành được, có cảnh báo, rollback được |
| Ban Giám đốc, pháp chế | Ngân sách, tiến độ, tuân thủ, kỳ đánh giá chuẩn |
| Đội phát triển | Kiến trúc rõ, thay được mô hình, kiểm thử được |

## 2. Architecture Constraints

| ID | Ràng buộc | Loại |
|---|---|---|
| TC-01 | On-premise trên cụm máy chủ nội bộ | Technical |
| TC-02 | Chỉ 1 GPU RTX 4090 (24 GB VRAM) | Technical |
| TC-03 | Không có luồng dữ liệu ra Internet | Technical |
| TC-04 | Chỉ mô hình AI mã nguồn mở tự triển khai | Technical |
| BC-01 | Ngân sách ≤ 15.000 USD | Business |
| BC-02 | Hoàn thành và kiểm thử lâm sàng trong 4 tháng | Business |
| BC-03 | Kịp kỳ đánh giá chuẩn quốc tế của bệnh viện | Business |
| BC-04 | Tuân thủ luật dữ liệu y tế (Nghị định 13/2023/NĐ-CP) | Business |

Chi tiết căn cứ phân loại và tác động: [LAB1_REPORT.md](../LAB1/LAB1_REPORT.md).

## 3. System Scope and Context

![C4 L1](../LAB5/diagrams/c4_level1_context.png)

IMRS tương tác với bác sĩ, quản trị viên CNTT, hệ thống định danh (OIDC), kho tài liệu phác đồ và kênh cảnh báo nội bộ, tất cả trong mạng bệnh viện. Luồng ra Internet bị cấm (TC-03, BC-04). Từ Lab 5, dịch vụ LLM (E-04) nằm trong ranh giới IMRS dưới dạng phân hệ LLM Serving. Nguồn: [`c4_level1_context.puml`](../LAB5/diagrams/c4_level1_context.puml), bản đầu tiên ở [`system_context.puml`](../LAB1/diagrams/system_context.puml).

## 4. Solution Strategy

| Mục tiêu | Chiến lược | Chi tiết |
|---|---|---|
| QA-01 | Gom lô động có hàng đợi giới hạn, cache câu trả lời, ưu tiên hỏi đáp hơn tác vụ nền, stream token | [ADR-0003](../adr/0003-cau-hinh-dynamic-batching.md), [Lab 5](../LAB5/LAB5_C4_SERVING.md) |
| QA-02, QA-05 | Pre-filter phân quyền tại Qdrant từ JWT; PIIRedactor trước mọi lời gọi LLM; truy vấn tham số hóa | [ADR-0001](../adr/0001-chon-vector-store.md), [ADR-0002](../adr/0002-co-che-phan-quyen-truy-xuat.md) |
| QA-03 | Circuit breaker + engine dự phòng CPU đặt khác node GPU | [Lab 5](../LAB5/LAB5_C4_SERVING.md) |
| QA-04 | Hàng đợi RabbitMQ bền vững, competing consumers, retry + DLQ | [Lab 3](../LAB3/LAB3_DYNAMIC.md), [ADR-0005](../adr/0005-chon-message-broker.md) |
| QA-06 | Execution Governor, Human-in-the-loop, sandbox Docker, least privilege | [ADR-0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md) |
| QA-07 | Registry N/N-1, Golden Set gate, canary, K-S drift, rollback tự động | Mục 8.4 |
| Modifiability | Kiến trúc phân lớp nghiêm ngặt; interface `ITextExtractor`, `INERModel`; connector bao CSDL | [Lab 2](../LAB2/LAB2_DIAGRAMS.md) |

## 5. Building Block View

### 5.1. Level 1 – Containers

![C4 L2](../LAB5/diagrams/c4_level2_container.png)

| Container | Trách nhiệm |
|---|---|
| Web App | Giao diện bệnh án, chat, ghi âm, màn hình phê duyệt |
| API Gateway (Nginx) | TLS, giới hạn kích thước, rate limit |
| IMRS Backend | WebUIController, QueryOrchestrator, RecordParser, PIIRedactor, AccessPolicy, CAAN governor |
| LLM Serving Gateway | Rate limit, cache, gom lô động, circuit breaker |
| Primary / Fallback LLM Engine | vLLM trên GPU / llama.cpp trên CPU |
| AI Workers | Faster-Whisper, BGE-M3, NER |
| RabbitMQ, Redis | Hàng đợi công việc; cache và bộ đếm |
| PostgreSQL 16, Qdrant | Dữ liệu quan hệ và nhật ký; vector có payload phân quyền |

### 5.2. Level 2 – Phân lớp IMRS Backend

![Layered View](../LAB2/diagrams/layered_view.png)

Bốn lớp Presentation → Business Logic → Persistence → Database, chỉ gọi xuống. Chi tiết lớp RecordParser và mô hình dữ liệu: [LAB2_DIAGRAMS.md](../LAB2/LAB2_DIAGRAMS.md).

### 5.3. Level 3 – LLM Serving Gateway

![C4 L3](../LAB5/diagrams/c4_level3_component.png)

## 6. Runtime View

| Kịch bản | Sơ đồ |
|---|---|
| Ghi âm bất đồng bộ, retry, DLQ, tra trạng thái (UC-04, QA-04) | [`sequence_async.png`](../LAB3/diagrams/sequence_async.png) |
| Hỏi đáp RAG có Pre-filter, nhánh "không đủ căn cứ" (UC-03, QA-05) | [`rag_sequence.png`](../LAB4/diagrams/rag_sequence.png) |
| Circuit breaker Closed → Open → Half-Open (QA-03) | [`sequence_circuit_breaker.png`](../LAB5/diagrams/sequence_circuit_breaker.png) |
| Tác vụ đa tác nhân qua Execution Governor (QA-06) | [`caan_hardened_architecture.png`](../LAB6/diagrams/caan_hardened_architecture.png) |

![RAG sequence](../LAB4/diagrams/rag_sequence.png)

## 7. Deployment View

![Deployment](../LAB5/diagrams/deployment_view.png)

Năm node trong VLAN y tế: App/Ingress, GPU (RTX 4090), Storage (RAID-10, sao lưu hằng đêm), Ops (giám sát, registry), máy trạm bác sĩ. Engine dự phòng đặt trên App node để vẫn chạy khi GPU node hỏng. Trọng số mô hình chỉ vào mạng qua ổ đĩa trung chuyển đã quét mã độc.

## 8. Cross-cutting Concepts

### 8.1. Bảo vệ PII

PIIRedactor chạy in-process ở ba chỗ: sau OCR/NER (RecordParser), sau Whisper (TranscriptionWorker) và trước mọi prompt (QueryOrchestrator). `ai_log` chỉ lưu `query_text_redacted`; số định danh lưu dạng băm. Dữ liệu đưa vào sandbox phân tích đã được che PII.

### 8.2. Phân quyền

Vai trò và khoa lấy từ JWT do IdP bệnh viện ký, TTL 15 phút. `AccessPolicy` dựng filter Qdrant; `RelationalDBConnector` lọc theo `department_id`. Khóa cache chứa vai trò và khoa.

### 8.3. Quan sát và kiểm toán

Mỗi truy vấn ghi `ai_log` (người hỏi, model_version, ttft_ms, is_fallback, security_flag) và `ai_log_citation`; mỗi bước agent ghi `agent_audit` kèm người phê duyệt. Prometheus thu TTFT, độ dài hàng đợi, kích thước lô và trạng thái circuit.

### 8.4. LLMOps (Lab 7)

![LLMOps](../LAB7/diagrams/llmops_lifecycle.png)

| Thành phần | Quy tắc |
|---|---|
| Model & Prompt Registry | Mỗi phiên bản có hash SHA-256, model card, prompt template đi kèm; luôn giữ N và N-1 sẵn sàng tải |
| Golden Set Gate | 300 câu hỏi do bác sĩ soạn kèm đáp án và đoạn trích chuẩn. Ngưỡng đạt: faithfulness ≥ 0,90; citation hợp lệ ≥ 95%; 0 rò rỉ PII; chặn 100% bộ 200 mẫu injection; TTFT p95 ≤ 2 s trên bộ tải mô phỏng |
| Human Approval | Hội đồng (bác sĩ trưởng khoa + CNTT) ký duyệt báo cáo gate; không có đường triển khai tự động bỏ qua bước này |
| Canary | 10% → 50% → 100% lưu lượng, mỗi bước ≥ 24 giờ |
| Telemetry thresholds | TTFT p95 > 2 s liên tục 10 phút; tỉ lệ lỗi > 1%; tỉ lệ degraded > 5%; tỉ lệ "không đủ căn cứ" > 2 lần mức nền; bác sĩ đánh dấu "không hữu ích" > 10% |
| Data drift | Hằng tuần, K-S 2 mẫu trên điểm top-1 truy xuất so với tuần tham chiếu; cảnh báo khi p < 0,05 **và** D > 0,15 (phụ lục A) |
| Rollback | Vượt ngưỡng trong canary → Canary Controller tự chuyển về N-1; mục tiêu ≤ 5 phút (engine CPU phục vụ trong lúc tải lại trọng số) |

### 8.5. Docs-as-Code

Tài liệu nằm cùng kho mã, viết bằng Markdown, sơ đồ dạng PlantUML. GitHub Actions chạy markdownlint, kiểm tra mỗi ADR đủ 4 mục và quét chuỗi giống khóa bí mật trên mọi pull request ([`.github/workflows/docs-check.yml`](../.github/workflows/docs-check.yml)).

## 9. Architecture Decisions

| ADR | Quyết định | Driver |
|---|---|---|
| [0001](../adr/0001-chon-vector-store.md) | Qdrant làm kho vector, truy cập qua gRPC 6334 | QA-01, QA-05, TC-01, BC-01 |
| [0002](../adr/0002-co-che-phan-quyen-truy-xuat.md) | Pre-filter phân quyền phía máy chủ từ JWT | QA-02, QA-05, BC-04 |
| [0003](../adr/0003-cau-hinh-dynamic-batching.md) | `MAX_BATCH_SIZE = 8`, `MAX_WAIT_TIME = 50 ms`, hàng đợi 64 | QA-01, TC-02 |
| [0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md) | Execution Governor, HITL, sandbox Docker, least privilege | QA-06, QA-02, BC-03 |
| [0005](../adr/0005-chon-message-broker.md) | RabbitMQ cho luồng ghi âm bất đồng bộ: durable queue, publisher confirms, DLQ | QA-04, UC-04 |

## 10. Quality Requirements

### 10.1. Ma trận truy vết ASR → ADR → Component → Diagram

| ASR | ADR | Component chịu trách nhiệm | Diagram |
|---|---|---|---|
| QA-01 | ADR-0003, ADR-0001 | BatchScheduler, ResponseCache, RateLimiter, VectorDBConnector, Qdrant | `c4_level3_component`, `rag_flowchart`, `capacity_estimation.xlsx` |
| QA-02 | ADR-0002, ADR-0004 | WebUIController, PIIRedactor, AccessPolicy, RelationalDBConnector, AuditLogger | `layered_view`, `rag_sequence`, `caan_hardened_architecture` |
| QA-03 | (Lab 5, mục 3) | CircuitBreaker, Primary/Fallback LLM Worker, Fallback LLM Engine | `sequence_circuit_breaker`, `deployment_view` |
| QA-04 | ADR-0005 | APIGateway, RabbitMQ, TranscriptionWorker | `cc_view` (Lab 3), `sequence_async` |
| QA-05 | ADR-0002, ADR-0001 | AccessPolicy, VectorDBConnector, Qdrant | `rag_flowchart`, `rag_sequence` |
| QA-06 | ADR-0004 | Execution Governor, Tool Gateway, Docker Sandbox, Approval Panel | `caan_hardened_architecture` |
| QA-07 | (SAD 8.4) | Model & Prompt Registry, Golden Set Evaluator, Canary Controller, Drift Detector | `llmops_lifecycle` |
| TC-02 | ADR-0003 | LLM Serving Gateway, AI Workers | `deployment_view` |
| TC-03, BC-04 | ADR-0002 | PIIRedactor, tường lửa VLAN, ổ đĩa trung chuyển | `c4_level1_context`, `deployment_view` |

Mọi ASR đều có ít nhất một component và một sơ đồ. QA-03 và QA-04 chưa có ADR riêng: quyết định nằm trong báo cáo Lab 3 và Lab 5, được ghi ở mục 11 như một khoản nợ tài liệu.

### 10.2. Kịch bản chất lượng

Đầy đủ 6 thành phần SEI: QA-01…QA-03 ở [Lab 1](../LAB1/LAB1_REPORT.md), QA-04 ở [Lab 3](../LAB3/LAB3_DYNAMIC.md), QA-05 ở [Lab 4](../LAB4/LAB4_RAG_DESIGN.md), QA-06 ở [Lab 6](../LAB6/LAB6_EVALUATION_REPORT.md).

## 11. Risks and Technical Debt

| # | Rủi ro / nợ | Mức | Xử lý |
|---|---|---|---|
| R-01 | Một GPU duy nhất: LLM, embedding, NER, Whisper tranh VRAM | Cao | Giới hạn `gpu_memory_utilization`, ưu tiên hỏi đáp, engine CPU dự phòng; đề xuất GPU thứ hai ở giai đoạn 2 |
| R-02 | Số liệu hiệu năng (S1 = 0,40 s, α = 0,15) là giả định | Cao | Đo lại tuần đầu kiểm thử lâm sàng, cập nhật bảng tính và ADR-0003 |
| R-03 | Gắn sai `department_id` khi nhập tài liệu gây lộ hoặc mất tài liệu mà không báo lỗi | Trung bình | Kiểm tra payload trong pipeline, đối soát hằng tuần |
| R-04 | PostgreSQL và Qdrant không có giao dịch chung, có thể sinh vector mồ côi | Trung bình | Job đối soát theo `qdrant_point_id` |
| R-05 | Human-in-the-loop thành hình thức nếu màn hình phê duyệt sơ sài | Trung bình | Thiết kế hiện khác biệt; đo thời gian duyệt |
| R-06 | Bộ phát hiện injection dựa trên mẫu bỏ sót biến thể mới | Trung bình | Chỉ dùng làm tín hiệu; an toàn nằm ở HITL và quyền tối thiểu |
| TD-01 | QA-03, QA-04 chưa có ADR riêng | Thấp | Viết ADR-0005 (circuit breaker) và ADR-0006 (hàng đợi STT) |
| TD-02 | Golden Set mới 300 câu, chủ yếu 2 khoa thử nghiệm | Thấp | Mở rộng theo từng khoa trước khi mở quyền |

## 12. Glossary

| Thuật ngữ | Nghĩa |
|---|---|
| ASR | Architecturally Significant Requirement – kịch bản chất lượng có ảnh hưởng kiến trúc |
| TTFT | Time To First Token – thời gian tới khi chữ đầu tiên của câu trả lời xuất hiện |
| RAG | Retrieval-Augmented Generation – truy xuất tài liệu rồi để LLM trả lời dựa trên đó |
| Pre-filter | Lọc theo quyền trong chính truy vấn vector, trước khi xếp hạng |
| PII | Thông tin định danh cá nhân |
| DLQ | Dead-Letter Queue – hàng đợi chứa công việc thất bại sau số lần thử tối đa |
| Circuit breaker | Cơ chế ngắt gọi tới thành phần đang lỗi và chuyển sang dự phòng |
| HITL | Human-in-the-loop – người phải phê duyệt trước khi hệ thống hành động |
| Golden Set | Bộ câu hỏi chuẩn có đáp án do chuyên gia soạn, dùng để chặn mô hình kém |
| Drift | Phân phối dữ liệu đầu vào hoặc đầu ra thay đổi so với lúc đánh giá |
| K-S | Kiểm định Kolmogorov–Smirnov hai mẫu |
| Canary | Triển khai dần cho một phần lưu lượng trước khi áp dụng toàn bộ |

## Phụ lục A – Kết quả kiểm định Data Drift (K-S)

Script: [`LAB7/scripts/simulate_ks_drift.py`](../LAB7/scripts/simulate_ks_drift.py) (chỉ dùng thư viện chuẩn, chạy được trong mạng air-gapped). Dữ liệu là điểm cosine top-1 của truy xuất RAG; tuần tham chiếu có 1.500 câu hỏi. Số liệu là **mô phỏng**.

| Tuần | d_stat | p_value | Kết luận |
|---|---|---|---|
| 1 – vận hành bình thường | 0,0464 | 0,0856 | Ổn định |
| 2 – thêm 300 phác đồ nhi khoa mới | 0,1202 | 9,18e-10 | Ổn định: p rất nhỏ nhưng D < 0,15, thay đổi có thật nhưng nhỏ |
| 3 – đổi mô hình embedding nhưng quên re-index | 0,5633 | 4,93e-209 | **DRIFT**: cảnh báo, chặn canary |

Tuần 2 cho thấy vì sao cần cả hai ngưỡng. Với hàng nghìn mẫu, K-S coi gần như mọi khác biệt là "có ý nghĩa thống kê" (p rất nhỏ). Ngưỡng D > 0,15 lọc ra những thay đổi đủ lớn để đáng hành động.

## Phụ lục B – Bảng so sánh phong cách viết cho hai đối tượng

| Khía cạnh | Executive Summary (Ban Giám đốc) | Mục 1–12 (đội kỹ thuật) |
|---|---|---|
| Câu hỏi cần trả lời | Có nên làm không, tốn bao nhiêu, rủi ro gì | Xây thế nào, vì sao chọn vậy, kiểm chứng ra sao |
| Thuật ngữ | Tránh viết tắt; "card đồ họa", "chữ đầu tiên của câu trả lời" | TTFT, Pre-filter, DLQ, circuit breaker |
| Con số | Ít, làm tròn, gắn với trải nghiệm (2 giây, 5 giây, 15.000 USD) | Đầy đủ p95/p99, tham số cấu hình, ngưỡng |
| Cấu trúc | Đoạn văn ngắn, kết thúc bằng đề nghị hành động | Bảng, sơ đồ, liên kết tới nguồn |
| Rủi ro | 3 rủi ro chính kèm cách xử lý | Danh sách rủi ro và nợ kỹ thuật có mức độ |
| Độ dài | Khoảng 595 từ (giới hạn 650) | Không giới hạn, ưu tiên truy vết đầy đủ |
