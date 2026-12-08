# ADR-0001: Chọn Qdrant làm kho vector cho phân hệ RAG

- **Trạng thái:** Accepted
- **Ngày:** 2026-11-02
- **Người quyết định:** Nguyễn Thế Huy (kiến trúc sư phụ trách IMRS)
- **Liên quan:** QA-01, QA-02, TC-01, TC-03, BC-01, BC-02, ADR-0002

## Context

Phân hệ RAG của IMRS cần lưu khoảng 100.000 vector (5.000 tài liệu phác đồ, chunk 512 token, BGE-M3 1024 chiều) và tìm top-k có lọc theo khoa với retrieval p95 ≤ 300 ms trong lúc 100 bác sĩ truy vấn đồng thời (QA-01). Lọc quyền phải diễn ra trong máy chủ CSDL, không dựa vào LLM (QA-02, ADR-0002). Mọi thứ phải chạy on-premise, không gọi dịch vụ ngoài (TC-01, TC-03), bằng phần mềm mã nguồn mở (BC-01), và đội phát triển chỉ có 4 tháng (BC-02).

Ba phương án được so sánh: Qdrant (vector DB chuyên dụng), pgvector (extension của PostgreSQL 16 sẵn có) và Milvus (vector DB phân tán).

## Decision

Dùng **Qdrant 1.x** chạy một node trên máy chủ lưu trữ nội bộ, truy cập qua **gRPC cổng 6334** từ `VectorDBConnector`. Collection `guideline_chunks` dùng HNSW cosine và có payload index trên `department_id`, `allowed_roles`, `embed_model`. Mọi truy vấn đi qua `VectorDBConnector`; lớp nghiệp vụ không gọi Qdrant trực tiếp.

Lý do chính:

1. Qdrant áp dụng điều kiện lọc payload **trong lúc** duyệt đồ thị HNSW (filterable HNSW). Vì vậy truy vấn có filter vẫn trả đủ k kết quả nếu có đủ tài liệu hợp lệ, đúng điều ADR-0002 cần.
2. Một node Qdrant với 100.000 vector 1024 chiều chỉ cần vài GB RAM và đạt mức độ trễ vài chục ms, dư cho 300 ms của QA-01.
3. Có bản Docker chạy offline, giấy phép Apache 2.0, không phát sinh chi phí (TC-03, BC-01).

## Alternatives

| Tiêu chí | Qdrant | pgvector | Milvus |
|---|---|---|---|
| Lọc metadata khi tìm ANN | Trong lúc duyệt HNSW, có payload index | Với index HNSW/IVFFlat, điều kiện `WHERE` được áp dụng sau khi quét index nên có thể trả ít hơn k dòng; từ 0.8.0 có iterative index scan để giảm hiện tượng này | Có lọc scalar khi tìm kiếm |
| Độ trễ ở quy mô 100k vector | Thấp | Thấp, nhưng phải tinh chỉnh `ef_search` khi có filter | Thấp |
| Vận hành on-premise | 1 container | Không thêm dịch vụ | Nhiều thành phần (etcd, MinIO, coordinator) |
| Chi phí / giấy phép | Apache 2.0 | PostgreSQL License | Apache 2.0 |
| Tách tải với CSDL bệnh án | Tách hẳn | Dùng chung PostgreSQL với giao dịch lâm sàng | Tách hẳn |
| Đường thoát (thay thế sau này) | Qua `VectorDBConnector` | Qua `VectorDBConnector` | Qua `VectorDBConnector` |

- **pgvector** bị loại vì truy vấn vector nặng sẽ chạy chung PostgreSQL với giao dịch bệnh án, và hành vi lọc sau index cần tinh chỉnh thêm để không thiếu kết quả. Đây là phương án dự phòng hợp lý nếu đội vận hành không muốn thêm dịch vụ mới.
- **Milvus** bị loại vì phần vận hành phân tán quá nặng so với 100.000 vector và một đội nhỏ có 4 tháng (BC-02).

## Consequences

### Tích cực

- Truy vấn có filter vẫn đủ k kết quả, nên lọc quyền nằm ở máy chủ CSDL (QA-02).
- Tải tìm kiếm vector không ảnh hưởng PostgreSQL chứa bệnh án.
- Vì có `VectorDBConnector`, đổi sang pgvector chỉ phải sửa một module (Modifiability, Lab 2).

### Tiêu cực (sinh viên tự phân tích)

- Thêm một hệ lưu trữ cần sao lưu, giám sát và nâng cấp. Bệnh viện phải tự làm vì không có dịch vụ quản lý (TC-01).
- Dữ liệu nằm ở hai nơi (PostgreSQL và Qdrant) không có giao dịch chung. Xóa một phác đồ ở PostgreSQL mà Qdrant lỗi thì sẽ còn vector "mồ côi" vẫn được trích dẫn. Cần job đối soát hằng đêm theo `qdrant_point_id`.
- Một node Qdrant là điểm lỗi đơn. Khi Qdrant ngừng, RAG phải trả lời "không đủ căn cứ" cho tới khi khôi phục từ snapshot. Chấp nhận được vì QA-03 chỉ đặt mục tiêu cho LLM, nhưng cần ghi vào rủi ro.
- Payload `department_id` phải được đồng bộ khi một phác đồ đổi khoa phụ trách. Nếu quên cập nhật, quyền truy cập sẽ sai lệch một cách âm thầm.
