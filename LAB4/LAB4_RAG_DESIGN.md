# LAB 4 – AI-Assisted Analysis & Design: Phân hệ RAG và ADR

**Hệ thống:** Intelligent Medical Record System (IMRS)  
**Môn học:** CMU-SE 403 – Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)  
**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907

Lab này dùng AI (Claude) làm trợ lý phân tích và thiết kế cho phân hệ hỏi đáp phác đồ (UC-03). Ngữ cảnh đưa cho AI nằm trong [`context-pack.md`](../context-pack.md). Mỗi lần dùng AI đều được ghi vào [`AI_LOG.md`](../AI_LOG.md) (mục L4-01 đến L4-05). Những chỗ AI sai và cách sửa được nêu ngay trong báo cáo.

## 1. Nhiệm vụ 1 – Architectural Drivers của phân hệ RAG

Cột **Nguồn** ghi rõ: *AI giữ nguyên* (AI đề xuất, sinh viên kiểm tra và giữ), *AI sửa* (AI đề xuất nhưng sinh viên phải sửa), *SV bổ sung* (AI không nêu ra).

| # | Nhóm | Driver | Truy vết | Nguồn |
|---|---|---|---|---|
| D-01 | Chức năng | Trả lời câu hỏi phác đồ kèm trích dẫn đoạn tài liệu nguồn | UC-03 | AI giữ nguyên |
| D-02 | Chức năng | Khi không có tài liệu đủ liên quan (score < 0,55), trả lời "không đủ căn cứ", không để LLM tự suy đoán | UC-03 luồng 3a | AI sửa: AI để LLM "trả lời dựa trên kiến thức chung", trái với UC-03 |
| D-03 | Chức năng | Lập chỉ mục phác đồ mới (ingestion) và che PII trước khi tạo vector | UC-03, BC-04 | SV bổ sung |
| D-04 | Chất lượng | TTFT p95 ≤ 2,0 s; retrieval p95 ≤ 300 ms với 100 bác sĩ đồng thời | QA-01 | AI sửa: AI đề xuất "TTFT < 1 s", không có căn cứ trong Lab 1 |
| D-05 | Chất lượng | Không đoạn tài liệu ngoài quyền nào vào ngữ cảnh LLM; kiểm tra quyền phía máy chủ | QA-02, QA-05 | AI sửa: AI đề xuất lọc bằng system prompt |
| D-06 | Chất lượng | Luôn lấy đủ k = 5 đoạn được phép nếu kho có đủ; ≥ 95% câu trả lời có ít nhất 1 trích dẫn hợp lệ | QA-05 | SV bổ sung |
| D-07 | Chất lượng | Modifiability: thay mô hình embedding (BGE-M3 → mô hình khác) mà không sửa QueryOrchestrator; chỉ cần re-index | TC-04 | AI giữ nguyên |
| D-08 | Chất lượng | Mọi truy vấn được ghi `ai_log` + `ai_log_citation` để kiểm toán | QA-02, BC-03 | SV bổ sung |
| D-09 | Ràng buộc | Embedding, vector DB, LLM chạy nội bộ, không gọi API ngoài | TC-01, TC-03 | AI giữ nguyên |
| D-10 | Ràng buộc | Embedding và LLM dùng chung 1 GPU RTX 4090 | TC-02 | SV bổ sung |
| D-11 | Ràng buộc | Chỉ phần mềm mã nguồn mở, không phí bản quyền | BC-01, TC-04 | AI giữ nguyên |

Kịch bản mới được đưa vào bộ driver của dự án:

| Thành phần | QA-05 – Phân quyền và độ đầy đủ khi truy xuất RAG |
|---|---|
| Source | Bác sĩ khoa Nội tim mạch đã đăng nhập |
| Stimulus | Hỏi một câu mà top-5 trên toàn kho có tài liệu của khoa khác |
| Artifact | AccessPolicy, VectorDBConnector, Qdrant |
| Environment | Vận hành bình thường, 100 phiên đồng thời |
| Response | Chỉ xếp hạng các đoạn của khoa mình và `COMMON`, trả đủ 5 đoạn được phép |
| Response Measure | 0 đoạn ngoài quyền trong ngữ cảnh (kiểm thử 500 cặp câu hỏi/khoa); số đoạn trả về = min(5, số đoạn được phép có score ≥ 0,55); ≥ 95% câu trả lời có trích dẫn hợp lệ; retrieval p95 vẫn ≤ 300 ms |

## 2. Nhiệm vụ 2 – So sánh phương án và kiểm chứng

### 2.1. Ba điểm quyết định

**D1 – Kho vector** (quyết định ở [ADR-0001](../adr/0001-chon-vector-store.md))

| Tiêu chí (gắn driver) | Qdrant | pgvector | Milvus |
|---|---|---|---|
| Lọc quyền khi tìm ANN (D-05, D-06) | Lọc trong lúc duyệt HNSW | Lọc sau index, có thể thiếu k | Có |
| Retrieval p95 ≤ 300 ms (D-04) | Đạt | Đạt (cần chỉnh `ef_search`) | Đạt |
| On-premise, offline (D-09) | 1 container | Sẵn trong PostgreSQL | Nhiều thành phần |
| Chi phí (D-11) | Miễn phí | Miễn phí | Miễn phí |
| Công vận hành (BC-02) | Thấp | Thấp nhất | Cao |
| Cô lập tải với CSDL bệnh án | Có | Không | Có |
| **Chọn** | ✔ | dự phòng | ✘ |

**D2 – Dịch vụ embedding** (quyết định ngay trong bài, không tách ADR riêng)

| Tiêu chí | BGE-M3 trên GPU, dịch vụ riêng | multilingual-e5-base trên CPU | Embedding nhúng trong QueryOrchestrator |
|---|---|---|---|
| Chất lượng tiếng Việt y khoa | Tốt, đa ngôn ngữ, chunk dài tới 8192 token | Khá, chuỗi tối đa 512 token | Tùy mô hình |
| Độ trễ embed 1 câu hỏi | khoảng 15–30 ms (GPU) | khoảng 80–150 ms (CPU) | như cột 1 |
| Tác động GPU (D-10) | Thêm khoảng 2 GB VRAM | Không | Thêm khoảng 2 GB VRAM |
| Thay mô hình (D-07) | Sửa cấu hình dịch vụ + re-index | Như cột 1 | Phải sửa và triển khai lại Orchestrator |
| Dùng chung ingestion/query | Có | Có | Không |
| Vận hành | Thêm 1 dịch vụ | Thêm 1 dịch vụ | Không thêm |
| **Chọn** | ✔ (CPU làm dự phòng khi GPU quá tải) | dự phòng | ✘ |

Mỗi vector lưu `embed_model` trong payload để truy vấn chỉ so vector cùng mô hình. Khi đổi mô hình, hệ thống re-index sang collection mới rồi chuyển alias, không có lúc trộn hai không gian vector.

**D3 – Cơ chế phân quyền** (quyết định ở [ADR-0002](../adr/0002-co-che-phan-quyen-truy-xuat.md))

| Tiêu chí | Pre-filter | Post-filter | Separate collections |
|---|---|---|---|
| Dữ liệu ngoài quyền rời CSDL? | Không | Có (vào bộ nhớ ứng dụng) | Không |
| Đủ k kết quả (D-06) | Có | Không (UNDERRUN) | Có |
| Độ trễ (D-04) | Như truy vấn thường | Phải lấy dư k, chậm hơn | Thường; chậm hơn nếu nhiều khoa |
| Phác đồ COMMON | 1 bản | 1 bản | Nhân bản hoặc truy vấn 2 lần |
| Thêm khoa mới | Thêm giá trị payload | Thêm giá trị payload | Tạo collection mới |
| Một chỗ để kiểm thử chính sách | `AccessPolicy` | Rải trong ứng dụng | Logic chọn collection |
| **Chọn** | ✔ | ✘ | ✘ |

### 2.2. Kiểm chứng khẳng định của AI bằng tài liệu chính thức

| # | Khẳng định của AI | Nguồn kiểm chứng | Kết luận |
|---|---|---|---|
| V1 | "Qdrant áp dụng filter trong lúc tìm kiếm HNSW nên kết quả có filter vẫn đủ limit." | Qdrant docs – *Filtering* và *Indexing / Payload index* (qdrant.tech/documentation/concepts/filtering, …/indexing) | **Đúng**, với điều kiện tạo payload index cho trường dùng lọc. Đã thêm payload index vào thiết kế. |
| V2 | "pgvector không hỗ trợ lọc metadata." | pgvector README – mục *Filtering* và *Iterative Index Scans* (github.com/pgvector/pgvector) | **Sai.** pgvector lọc được bằng `WHERE`, nhưng với index xấp xỉ thì điều kiện áp dụng sau khi quét index nên có thể trả ít hơn k dòng; bản 0.8.0 thêm iterative index scan để giảm hiện tượng này. Bảng D1 đã sửa theo nguồn. |
| V3 | "Qdrant dùng cổng 6333 cho cả REST và gRPC." | Qdrant docs – *Installation / Configuration* | **Sai một phần**: REST là 6333, gRPC là **6334**. Sơ đồ đã ghi `gRPC :6334`. |
| V4 | "Authorize Actors là chiến thuật bảo mật." | Bass, Clements, Kazman – *Software Architecture in Practice* (4th ed.), chương Security, nhóm *Resist Attacks* (tài liệu SEI dùng trong môn học) | **Đúng.** Dùng tên này trong ADR-0002. |
| V5 | "BGE-M3 nhận đầu vào tới 8192 token, vector dense 1024 chiều." | Model card BAAI/bge-m3 | **Đúng.** |

### 2.3. AI có tự phát hiện vi phạm ràng buộc PII không?

Không. Khi được hỏi "thiết kế pipeline RAG", bản nháp đầu tiên của AI đưa câu hỏi gốc của bác sĩ (có thể chứa tên, số hồ sơ bệnh nhân) thẳng vào prompt LLM và vào `ai_log`. AI chỉ thêm PIIRedactor sau khi được nhắc lại BC-04, dù BC-04 đã có sẵn trong context pack. AI cũng đề xuất ghi log "toàn bộ prompt để debug". Với dữ liệu y tế, đề xuất này tạo ra một kho PII thứ hai. Thiết kế cuối chỉ lưu `query_text_redacted` và `chunk_id` (xem AI_LOG L4-03). Bài học rút ra: ràng buộc pháp lý phải do người kiểm tra, AI không tự áp dụng nhất quán.

### 2.4. Vì sao Pre-filter an toàn hơn Post-filter

Pre-filter là chiến thuật *Authorize Actors* đặt tại nơi dữ liệu nằm. Câu hỏi "người này được đọc đoạn nào" được trả lời **trước** khi xếp hạng, bằng điều kiện dựng từ JWT đã ký. Đoạn ngoài quyền không bao giờ được đọc ra khỏi Qdrant, không vào bộ nhớ ứng dụng, cache, log hay prompt. Với Post-filter, mọi đoạn trong top-k toàn kho đều đi vào ứng dụng trước, và an toàn phụ thuộc vào việc *mọi* đường mã nhớ gọi bước lọc. Một lỗi duy nhất, chẳng hạn một endpoint debug hay một lần cache trước khi lọc, là đủ gây rò rỉ. Kiểm tra quyền như vậy không thể chứng minh ở một chỗ.

Post-filter trả **ít hơn k** kết quả vì phép cắt top-k diễn ra trên toàn kho, *trước* khi biết đoạn nào hợp lệ. Gọi m là số đoạn ngoài quyền trong top-k toàn kho; sau khi lọc chỉ còn k − m đoạn, dù kho có thể còn rất nhiều đoạn hợp lệ xếp hạng thấp hơn một chút. Bác sĩ ở khoa nhỏ chịu thiệt nhiều nhất, vì tài liệu khoa lớn chiếm hết top-k. Trong PoC (mục 5), câu hỏi về COPD của bác sĩ tim mạch còn **0/3** đoạn: toàn bộ top-3 là tài liệu khoa Hô hấp.

## 3. Nhiệm vụ 3 – Sơ đồ kiến trúc RAG

### 3.1. Luồng Ingestion và Query

![RAG flowchart](diagrams/rag_flowchart.png)

Mã nguồn: [`diagrams/rag_flowchart.puml`](diagrams/rag_flowchart.puml). Bốn thành phần thêm so với Lab 2 có nền xanh: `AccessPolicy`, `ResponseCache`, `AuditLogger`, cùng `PIIRedactor` đặt ở cả hai luồng.

### 3.2. Sequence hỏi đáp có lọc quyền

![RAG sequence](diagrams/rag_sequence.png)

Mã nguồn: [`diagrams/rag_sequence.puml`](diagrams/rag_sequence.puml). Nhánh `alt` đầu tiên xử lý trường hợp không tìm thấy tài liệu phù hợp (D-02).

### 3.3. Rà soát sơ đồ do AI sinh

| # | Tiêu chí kiểm tra | Lỗi trong bản AI sinh | Đã sửa |
|---|---|---|---|
| 1 | Tên thành phần nhất quán với Lab 2–3 | Dùng `RAGService`, `VectorStore` thay vì `QueryOrchestrator`, `VectorDBConnector` | Đổi về tên Lab 2 |
| 2 | Đủ thành phần bảo mật | Thiếu `AccessPolicy`, `PIIRedactor` trong luồng query | Bổ sung |
| 3 | Nhãn giao thức trên connector | Chỉ ghi "calls"; cổng Qdrant ghi 6333 | Ghi `HTTP/REST`, `gRPC :6334`, `SQL/TCP :5432` |
| 4 | Không có đường đi vòng qua lớp kiểm soát | Orchestrator gọi Qdrant trực tiếp, bỏ qua connector | Mọi truy cập đi qua `VectorDBConnector` |
| 5 | Có nhánh lỗi / không có kết quả | Không có | Thêm `alt` "không đủ căn cứ" |
| 6 | Không có luồng ra ngoài mạng (TC-03) | Gợi ý "OpenAI embeddings" làm phương án | Bỏ; chỉ mô hình nội bộ |

## 4. Nhiệm vụ 4 – ADR

- [ADR-0001: Chọn Qdrant làm kho vector](../adr/0001-chon-vector-store.md)
- [ADR-0002: Phân quyền truy xuất RAG bằng Pre-filter phía máy chủ](../adr/0002-co-che-phan-quyen-truy-xuat.md)

Cả hai theo mẫu Michael Nygard (Context – Decision – Alternatives – Consequences). Phần hệ quả tiêu cực do sinh viên tự phân tích, ví dụ vector "mồ côi" khi hai kho lệch nhau, hay khóa cache thiếu khoa tạo đường vòng qua Pre-filter.

## 5. Mở rộng – PoC trên laptop

Script [`scripts/simulate_rag_verifier.py`](scripts/simulate_rag_verifier.py) chỉ dùng thư viện chuẩn Python. Embedder dựa trên luật biến văn bản thành vector 5 chiều (tim mạch, nội tiết, nhiễm khuẩn, nhi, hô hấp) rồi chuẩn hóa L2; kho có 10 phác đồ thuộc 5 khoa và `COMMON`. Kết quả chạy với k = 3:

```text
[CARDIO] Bệnh nhân suy tim có đái tháo đường thì dùng insulin và statin thế nào?
  Pre-filter : D08(0.832), D02(0.832), D01(0.832)
  Post-filter: D08(0.832), D02(0.832) -> 2/3 UNDERRUN
[PEDS] Trẻ sơ sinh sốt cao, chọn kháng sinh và liều theo cân nặng ra sao?
  Pre-filter : D05(0.981), D07(0.789), D06(0.588)
  Post-filter: D05(0.981), D07(0.789) -> 2/3 UNDERRUN
[CARDIO] Xử trí COPD đợt cấp khó thở, khí dung thế nào?
  Pre-filter : D08(0.000), D07(0.000), D02(0.000)
  -> mọi điểm < 0.55: trả lời 'không đủ căn cứ', không gọi LLM
  Post-filter: (rỗng) -> 0/3 UNDERRUN
cos(q, D01) = 0.832050; cos(7.5*q, D01) = 0.832050
```

Nhận xét:

- Cả ba câu, Pre-filter đều trả đủ 3 đoạn hợp lệ, còn Post-filter thiếu. Câu thứ ba cho thấy vì sao cần ngưỡng score: đoạn hợp lệ có, nhưng không liên quan (điểm 0), nên hệ thống trả lời "không đủ căn cứ" thay vì đưa rác vào prompt.
- **Cosine chỉ đo hướng.** cos(a, b) = a·b / (‖a‖‖b‖). Nhân a với hằng số c > 0 thì tử số và mẫu số cùng nhân c, nên điểm không đổi (0,832050 trong cả hai trường hợp). Vì thế một tài liệu dài, lặp từ khóa nhiều lần (vector "dài" hơn) không được ưu tiên hơn tài liệu ngắn có cùng chủ đề. Khi vector đã chuẩn hóa L2 thì cosine bằng tích vô hướng, và Qdrant dùng tính chất này để tính nhanh.
- Script có `assert` tự kiểm tra: Pre-filter luôn đủ k và không bao giờ trả tài liệu ngoài quyền; có ít nhất một ca UNDERRUN; cosine bất biến khi nhân hằng số.
