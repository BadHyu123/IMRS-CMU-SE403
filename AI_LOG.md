# Nhật ký sử dụng AI (AI_LOG) – IMRS, Lab 4–7

**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907  
**Công cụ AI:** Claude (Anthropic), dùng qua giao diện trò chuyện và Claude Code.  
**Quy ước:** mỗi mục ghi mục đích, prompt (rút gọn), kết quả AI, đánh giá của sinh viên và phần đã sửa. Ngữ cảnh chung đưa cho AI là [`context-pack.md`](context-pack.md); không dữ liệu bệnh nhân thật nào được đưa vào prompt.

## Lab 4 – Phân hệ RAG

| ID | Mục đích / prompt | Kết quả AI | Đánh giá và chỉnh sửa của sinh viên |
|---|---|---|---|
| L4-01 | "Dựa trên context pack, liệt kê architectural drivers cho phân hệ RAG, chia 3 nhóm." | 9 driver; có "TTFT < 1 s" | Số 1 s không có trong Lab 1; sửa thành TTFT p95 ≤ 2,0 s, retrieval p95 ≤ 300 ms. Bổ sung D-03 (ingestion che PII), D-06 (đủ k), D-08 (audit), D-10 (GPU dùng chung). |
| L4-02 | "So sánh Qdrant, pgvector, Milvus cho 100k vector, có lọc theo khoa." | Bảng so sánh; khẳng định "pgvector không lọc metadata được" | Sai. Tra README pgvector: lọc được bằng `WHERE`, nhưng với index xấp xỉ có thể thiếu kết quả; 0.8.0 có iterative scan. Sửa bảng D1 và ADR-0001. |
| L4-03 | "Thiết kế pipeline RAG cho câu hỏi của bác sĩ." | Pipeline đưa câu hỏi gốc vào prompt và ghi "toàn bộ prompt" vào log | Vi phạm BC-04 dù context pack đã nêu. Thêm PIIRedactor trước LLM; `ai_log` chỉ lưu `query_text_redacted` và `chunk_id`. Ghi nhận hạn chế: AI không tự áp dụng ràng buộc pháp lý. |
| L4-04 | "Sinh PlantUML cho luồng ingestion và query." | Sơ đồ dùng `RAGService`, `VectorStore`, Qdrant cổng 6333, không có nhánh lỗi | Đổi tên theo Lab 2; gRPC là 6334 (tra tài liệu Qdrant); thêm `AccessPolicy`, `AuditLogger`, `ResponseCache`, nhánh "không đủ căn cứ". Bảng rà soát 6 tiêu chí ở báo cáo Lab 4. |
| L4-05 | "Viết script Python mô phỏng pre-filter và post-filter, không dùng thư viện ngoài." | Script dùng numpy, embedder ngẫu nhiên | Viết lại bằng thư viện chuẩn với embedder dựa trên luật 5 chiều để kết quả giải thích được; thêm ngưỡng 0,55 và `assert` tự kiểm tra. |

## Lab 5 – C4 và LLM Serving

| ID | Mục đích / prompt | Kết quả AI | Đánh giá và chỉnh sửa của sinh viên |
|---|---|---|---|
| L5-01 | "Ánh xạ các kỹ thuật serving sang chiến thuật của Bass et al." | Dùng "Circuit Breaker" như tên chiến thuật giáo trình | Circuit breaker là mẫu thiết kế, không phải tên chiến thuật SEI; ánh xạ lại thành *Exception Detection* + *Removal from Service*; thêm *Bound Queue Sizes*, *Prioritize Events*. |
| L5-02 | "Sinh C4-PlantUML level 1, 2, 3 cho IMRS." | L2 chứa cả RateLimiter, CircuitBreaker; mũi tên Internet → IMRS | Chuyển component xuống L3; đổi hướng mũi tên IMRS → Internet, nét đứt đỏ; dùng `BiRel` cho request/response. |
| L5-03 | "Tính ρ cho lô 1, 4, 8 với λ = 3,33." | Tính đúng ρ nhưng cộng TTFT bằng S(b) × số lô trong hàng đợi | Thay bằng xấp xỉ M/D/1; kiểm tra tay 2 dòng; dựng bảng tính bằng công thức Excel. |
| L5-04 | "Viết mô phỏng asyncio cho dynamic batching." | Mô phỏng dùng `asyncio.sleep` với thời gian thu nhỏ 50 lần | Trên Windows đồng hồ asyncio sai khoảng 15 ms, làm hỏng phép đo; đổi sang mô phỏng sự kiện rời rạc tất định. Phát hiện thêm: lô trung bình chỉ khoảng 1,8, biên dư mỏng hơn bảng tính. |
| L5-05 | "Đề xuất MAX_BATCH_SIZE và MAX_WAIT_TIME, viết ADR." | Đề xuất lô 4, chờ 200 ms | Mô phỏng cho thấy 200–500 ms làm tăng TTFT lúc vắng mà không lợi gì; lô 4 vỡ khi tải gấp đôi. Chọn lô 8, 50 ms (ADR-0003). |

## Lab 6 – ATAM cho CAAN

| ID | Mục đích / prompt | Kết quả AI | Đánh giá và chỉnh sửa của sinh viên |
|---|---|---|---|
| L6-01 | "Xây utility tree cho CAAN với 7 thuộc tính." | Performance và Cost ở (H, H), Safety ở (M, M) | Không phù hợp bệnh viện; nâng Security, Safety lên (H, H), hạ Cost xuống (M, M). |
| L6-02 | "Đóng vai red-team, tìm cách phá kiến trúc CAAN." | Nêu injection, RCE, fork bomb, thử lại không backoff, rò rỉ giữa phiên qua Redis | Hữu ích; giữ R2, R6, SC-5. Bổ sung phần AI bỏ sót: R4 (Orchestrator có quyền ghi), R7, R8 (không tách đề xuất và thực hiện, không audit). |
| L6-03 | "Đề xuất biện pháp cho SC-4 (tự ghi lịch)." | "Thêm vào system prompt: không bao giờ ghi khi chưa được phép" | Loại: biện pháp nằm trong prompt có thể bị injection ghi đè. Thay bằng HITL trong governor (ADR-0004). |
| L6-04 | "Viết Dockerfile và lệnh chạy sandbox an toàn." | Có `--network none`, `--read-only`; đề xuất gVisor trên GPU node | Thêm `--cap-drop ALL`, `no-new-privileges`, `--pids-limit`, `--memory-swap`, `timeout --kill-after`; bỏ gVisor trên GPU (không cần GPU, gVisor hỗ trợ CUDA hạn chế). |
| L6-05 | "Redis có phân quyền theo khóa không?" | "Không, phải tách instance" | Sai: Redis 6+ có ACL theo mẫu khóa. Dùng ACL theo tiền tố `task:<patient_id>:<session_id>:*`. |
| L6-06 | "Viết script mô phỏng Execution Governor." | Governor kiểm tra giới hạn sau khi chạy bước | Sửa để kiểm tra trước khi chạy (không để bước vượt ngân sách chạy rồi mới dừng); thêm kịch bản injection và timeout; thêm `assert`. |

## Lab 7 – SAD, LLMOps, Docs-as-Code

| ID | Mục đích / prompt | Kết quả AI | Đánh giá và chỉnh sửa của sinh viên |
|---|---|---|---|
| L7-01 | "Dựng khung SAD arc42 12 mục từ báo cáo Lab 1–6." | Khung đủ 12 mục, nhiều `[CẦN BỔ SUNG]` | Giữ khung; điền và kiểm từng mục theo nguồn. |
| L7-02 | "Viết Executive Summary ≤ 650 từ cho Ban Giám đốc." | 710 từ, nhiều thuật ngữ (TTFT, RAG, vector) | Rút còn khoảng 595 từ; thay thuật ngữ bằng diễn đạt thường ngày; thêm đề nghị hành động cụ thể. |
| L7-03 | "Kiểm tra nhất quán số liệu trong SAD với các lab." | Không phát hiện lỗi | Sinh viên tự tìm thấy 4 lỗi (TTFT 1,5 s, GPU thứ hai, lô 4, ngưỡng drift). AI kiểm tra tính nhất quán kém khi nó vừa là tác giả bản nháp. |
| L7-04 | "Thiết kế quy trình LLMOps cho môi trường air-gapped." | Có bước "pull model từ Hugging Face" | Vi phạm TC-03; thay bằng ổ đĩa trung chuyển đã quét mã độc vào Registry nội bộ. |
| L7-05 | "Viết kiểm định K-S không cần scipy." | Công thức p-value đúng nhưng trả p = 0 khi D = 0 | Thêm nhánh λ nhỏ (p = 1); thêm ngưỡng D > 0,15 sau khi thấy tuần 2 có p rất nhỏ dù thay đổi nhỏ. |
| L7-06 | "Viết GitHub Actions kiểm tra tài liệu." | Workflow dùng `markdownlint-cli` cũ, không kiểm tra ADR | Đổi sang `markdownlint-cli2-action`; thêm bước kiểm tra 4 mục ADR, quét bí mật, chạy `tests/`. Thử bằng PR cố ý làm hỏng ADR (đỏ → xanh). |

## Phản tư tổng kết Lab 4–7

Qua bốn lab, AI giúp nhiều nhất ở việc **mở rộng không gian lựa chọn**: liệt kê phương án, gợi ý rủi ro, dựng khung tài liệu và sơ đồ nhanh hơn nhiều so với tự làm. Những phần như bảng so sánh ba phương án, danh sách tấn công khi red-team, hay khung 12 mục arc42 vốn tốn nhiều thời gian gõ nhưng ít đòi hỏi phán đoán. AI làm tốt các phần này.

Ngược lại, gần như mọi chỗ cần **phán đoán theo bối cảnh** đều phải sửa. AI đề xuất con số hiệu năng không có nguồn (TTFT < 1 s, 1,5 s), bỏ qua ràng buộc pháp lý dù đã được cung cấp (đưa PII vào log và prompt), quên ràng buộc air-gapped (tải mô hình từ Hugging Face, embeddings đám mây), và xếp ưu tiên như cho một hệ thương mại thay vì bệnh viện. Nguy hiểm hơn là các khẳng định sai về sản phẩm được nói rất tự tin: pgvector "không lọc được", Redis "không có ACL", Qdrant "dùng 6333 cho gRPC". Nếu không tra tài liệu chính thức, mỗi lỗi này sẽ đi thẳng vào một ADR và dẫn tới quyết định sai.

Bài học thứ hai là AI có xu hướng đề xuất **kiểm soát nằm trong chính LLM**: thêm câu vào system prompt, dùng LLM khác làm giám khảo. Với hệ y tế, các kiểm soát quyết định phải nằm ở nơi mô hình không thay đổi được: mã điều phối, quyền truy cập, hạ tầng container, chữ ký của con người. Lab 6 làm rõ điều này nhất.

Bài học thứ ba là AI **kiểm tra chính bản nháp của nó rất kém**. Khi được yêu cầu rà soát SAD do nó viết, AI báo "không có lỗi", trong khi có ít nhất bốn chỗ lệch với các lab trước. Việc đối chiếu chéo phải do người làm, hoặc tự động hóa bằng kiểm thử như `tests/test_repo.py` (liên kết, cấu trúc ADR, script tự kiểm).

Cách làm em giữ lại cho các dự án sau: đưa cho AI một context pack ngắn chứa ràng buộc và số liệu gốc; yêu cầu AI nêu rõ giả định; coi mọi con số và mọi khẳng định về sản phẩm là chưa kiểm chứng cho tới khi tra được nguồn; và viết script có `assert` cho những gì có thể tính được, để chính kết quả chạy chứ không phải lời AI là bằng chứng.
