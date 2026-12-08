# ADR-0002: Phân quyền truy xuất RAG bằng Pre-filter phía máy chủ

- **Trạng thái:** Accepted
- **Ngày:** 2026-11-02
- **Người quyết định:** Nguyễn Thế Huy
- **Liên quan:** QA-02, QA-05, QA-01, BC-04, ADR-0001

## Context

Bác sĩ chỉ được đọc phác đồ của khoa mình và phác đồ dùng chung (`COMMON`). Nếu một đoạn tài liệu ngoài quyền lọt vào ngữ cảnh, LLM có thể trích nó vào câu trả lời và quyền truy cập bị vượt qua một cách gián tiếp. Đây là vi phạm QA-02 và BC-04. Đồng thời, câu trả lời phải dựa trên đủ k = 5 đoạn liên quan nhất mà bác sĩ được phép xem, nếu không chất lượng trích dẫn giảm (QA-05).

Có ba cách đặt kiểm tra quyền:

1. **Pre-filter:** đưa điều kiện quyền vào chính truy vấn ANN; Qdrant chỉ xếp hạng các điểm thỏa điều kiện.
2. **Post-filter:** lấy top-k trên toàn kho rồi loại bỏ các đoạn không có quyền trong ứng dụng.
3. **Separate collections:** mỗi khoa một collection, chọn collection theo vai trò.

## Decision

Dùng **Pre-filter**. Thành phần `AccessPolicy` dựng `Filter{must: department_id ∈ {khoa của user, COMMON}, allowed_roles ∋ role}` **chỉ từ claims của JWT đã ký**, không từ nội dung câu hỏi. `VectorDBConnector.searchTopK()` bắt buộc nhận tham số filter; API không có biến thể nào tìm kiếm mà không có filter. Đây là chiến thuật *Authorize Actors* (nhóm Resist Attacks, Bass et al.) đặt ở tầng dữ liệu.

## Alternatives

- **Post-filter bị loại.** Thứ nhất, dữ liệu ngoài quyền đã rời khỏi Qdrant và đi vào bộ nhớ ứng dụng. Chỉ cần một lỗi lập trình bỏ qua bước lọc là có rò rỉ. Thứ hai, vì lọc diễn ra **sau** khi đã cắt top-k, nếu 3 trong 5 kết quả đầu thuộc khoa khác thì chỉ còn 2 đoạn (**UNDERRUN**). Script `LAB4/scripts/simulate_rag_verifier.py` cho thấy cả 3 câu hỏi mẫu đều bị thiếu (2/3, 2/3, 0/3). Muốn bù thì phải lấy `k × hệ số` rồi lọc, làm tăng độ trễ (QA-01) mà vẫn không bảo đảm đủ.
- **Separate collections bị loại.** Phác đồ `COMMON` phải nhân bản vào mọi collection, hoặc phải truy vấn hai collection rồi trộn điểm. Thêm khoa mới phải tạo collection mới, và bác sĩ làm việc ở hai khoa phải truy vấn nhiều collection. Cách này tốn công vận hành và khó đổi chính sách, trong khi Pre-filter với payload index đã cho mức cô lập tương đương.

## Consequences

### Tích cực

- Đoạn tài liệu ngoài quyền không bao giờ rời khỏi Qdrant, nên kiểm tra quyền không phụ thuộc vào LLM hay prompt (QA-02).
- Luôn đủ k kết quả khi khoa có đủ tài liệu, không bị UNDERRUN (QA-05).
- Chính sách quyền nằm ở một chỗ (`AccessPolicy`), dễ kiểm thử bằng bảng quyết định.

### Tiêu cực (sinh viên tự phân tích)

- Quyền chỉ đúng khi payload đúng. Gán nhầm `department_id` lúc ingestion sẽ gây lộ hoặc mất tài liệu mà không có lỗi nào được báo. Cần kiểm tra payload trong pipeline ingestion và audit định kỳ.
- Bộ lọc quá hẹp (khoa ít tài liệu) làm HNSW phải duyệt nhiều hơn. Phải giữ payload index và theo dõi retrieval p95 theo từng khoa.
- `ResponseCache` phải dùng khóa có cả khoa và vai trò (`hash(role, dept, q)`). Nếu khóa chỉ có câu hỏi, cache sẽ trả câu trả lời của khoa khác, tức là một đường vòng qua Pre-filter.
- Thay đổi quyền (bác sĩ chuyển khoa) chỉ có hiệu lực khi JWT được cấp lại. Cần TTL token ngắn (15 phút) và thu hồi token khi đổi khoa.
