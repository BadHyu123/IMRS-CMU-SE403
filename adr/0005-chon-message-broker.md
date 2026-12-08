# ADR-0005: Chọn message broker cho luồng ghi âm bất đồng bộ

- **Trạng thái:** Accepted
- **Ngày:** 2026-12-08
- **Người quyết định:** Nguyễn Thế Huy
- **Liên quan:** UC-04, QA-04, TC-01, TC-02, BC-01, BC-02

## Context

Lab 3 tách việc nhận tệp ghi âm khỏi việc chuyển giọng nói thành văn bản. APIGateway chỉ trả `202 Accepted` sau khi công việc đã được lưu bền vững; TranscriptionWorker lấy việc ra xử lý trên GPU dùng chung với LLM (TC-02). QA-04 đòi time-to-acknowledge p95 ≤ 200 ms, không mất công việc khi worker hoặc broker khởi động lại, thử lại tối đa 3 lần rồi chuyển vào hàng đợi lỗi. Lưu lượng nhỏ: cao điểm khoảng 30 tệp trong 60 giây, mỗi thông điệp chỉ mang `job_id` và đường dẫn tệp (vài trăm byte). Broker phải tự triển khai trong mạng nội bộ (TC-01), không tốn phí bản quyền (BC-01), và đội ba người phải vận hành được trong 4 tháng (BC-02).

## Decision

Dùng **RabbitMQ 3.13** (AMQP 0-9-1), một node, chạy trên App node:

- Hàng đợi `stt.jobs` khai báo `durable`, thông điệp gửi với `delivery_mode = 2`; gateway bật *publisher confirms* và chỉ trả `202` khi broker xác nhận.
- Worker dùng `prefetch = 1` và ack thủ công sau khi đã ghi kết quả vào PostgreSQL (at-least-once); worker phải idempotent theo `job_id`.
- Đếm số lần giao lại qua header; quá 3 lần thì *dead-letter* sang `stt.jobs.dlq` và phát cảnh báo cho quản trị viên.
- Backpressure: `x-max-length = 500`, `overflow = reject-publish`; gateway trả `503 Retry-After` khi hàng đợi đầy.

## Alternatives

- **Redis Streams** (Redis đã có trong hệ thống): không thêm thành phần mới, có consumer group và `XACK`. Nhưng độ bền phụ thuộc cấu hình AOF `fsync`; dead-letter và đếm số lần giao lại phải tự viết bằng `XPENDING`/`XCLAIM`. Đội phải tự xây phần mà QA-04 đòi hỏi. Loại.
- **Apache Kafka**: bền và thông lượng rất cao, nhưng cần cụm nhiều broker (KRaft) để đạt độ bền mong muốn, quá nặng cho 30 thông điệp mỗi phút. Kafka không có hàng đợi lỗi sẵn có và không cân bằng theo từng thông điệp như `prefetch = 1`. Loại.
- **Bảng PostgreSQL làm hàng đợi** (`SELECT … FOR UPDATE SKIP LOCKED`): không thêm thành phần, giao dịch cùng CSDL với kết quả. Nhưng worker phải poll liên tục, và tải polling đổ lên chính CSDL bệnh án. Giữ làm phương án dự phòng nếu phải bỏ RabbitMQ.
- **Giữ đồng bộ (không broker)**: mô phỏng Lab 3 cho thấy khoảng 70% yêu cầu hết thời gian chờ ở cao điểm. Loại.

## Consequences

### Tích cực

- Thời gian xác nhận chỉ gồm kiểm tra tệp, ghi một dòng `audio_job` và một lần publish có confirm. Thời gian này không phụ thuộc tải GPU, nên đáp ứng ack p95 ≤ 200 ms (QA-04).
- Worker crash trước khi ack thì thông điệp được giao lại; dead-letter có sẵn nên không phải tự viết logic thử lại và DLQ.
- `prefetch = 1` tự cân bằng việc giữa các worker và giới hạn số tệp đang chiếm GPU cùng lúc, nên ít tranh chấp với LLM (TC-02).
- Thay broker sau này chỉ đổi connector AMQP; port `p_amqp_pub` của gateway và `p_consume` của worker giữ nguyên hợp đồng (Lab 3, C&C view).

### Tiêu cực (sinh viên tự phân tích)

- Thêm một thành phần phải vận hành, giám sát và sao lưu. Một node RabbitMQ là điểm lỗi đơn: khi broker chết, gateway trả `503` và bác sĩ phải gửi lại. Chấp nhận được vì không mất việc đã xác nhận; khi cần độ sẵn sàng cao hơn thì chuyển sang quorum queue ba node.
- At-least-once nghĩa là có thể xử lý trùng; worker phải kiểm tra `job_id` đã có kết quả trước khi ghi, nếu quên sẽ tạo hai bản ghi văn bản cho cùng một tệp.
- Kết quả đến chậm hơn đồng bộ khi hàng đợi dài (time-to-result p95 khoảng 3,5 phút ở cao điểm), nên giao diện phải hiển thị trạng thái công việc rõ ràng.
