# LAB 3 – Runtime and Dynamic Behavior Modeling: Component & Connector View

**Hệ thống:** Intelligent Medical Record System (IMRS)  
**Môn học:** CMU-SE 403 – Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)  
**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907

## 0. Phạm vi và driver mới

Lab 2 đã có C&C View tổng thể của IMRS (`LAB2/diagrams/cc_view.puml`). Lab 3 phóng to một luồng runtime mà Lab 2 mới chỉ nhắc qua: bác sĩ **ghi âm lời khám bệnh** rồi gửi lên để hệ thống chuyển thành văn bản (speech-to-text) và lưu vào bệnh án. Đây là tác vụ nặng GPU, kéo dài vài chục giây, nên là trường hợp điển hình để so sánh REST đồng bộ với hàng đợi bất đồng bộ.

Luồng này bổ sung một use case và một kịch bản chất lượng, giữ nguyên ID của Lab 1:

| ID | Nội dung |
|---|---|
| UC-04 | **Tải ghi âm khám bệnh và chuyển thành văn bản.** Bác sĩ ghi âm (≤ 10 phút, ≤ 25 MB) trên trình duyệt, gửi lên; hệ thống trả mã công việc ngay, chạy Whisper ở nền, che PII trong văn bản rồi gắn vào bệnh án; bác sĩ xem trạng thái và xác nhận văn bản. |
| QA-04 | **Performance + Availability của luồng ghi âm.** Xem bảng dưới. |

| Thành phần | QA-04 – Tiếp nhận ghi âm bất đồng bộ |
|---|---|
| Source | Bác sĩ đã đăng nhập (30 bác sĩ gửi gần như cùng lúc sau giao ban sáng). |
| Stimulus | Gửi tệp ghi âm trung bình 3 phút (`POST /audio`). |
| Artifact | APIGateway, MessageQueue (RabbitMQ), TranscriptionWorker, PostgreSQL. |
| Environment | Cao điểm: 30 tệp trong 60 giây; GPU RTX 4090 đang đồng thời phục vụ LLM (TC-02). |
| Response | Gateway ghi nhận công việc, trả `202 Accepted` kèm `job_id`; worker xử lý nền; lỗi tạm thời được thử lại, lỗi lặp lại được chuyển vào hàng đợi lỗi (DLQ) và báo quản trị viên. |
| Response Measure | Time-to-acknowledge p95 ≤ 200 ms; 0 công việc bị mất khi worker hoặc broker khởi động lại; tối đa 3 lần thử lại rồi vào DLQ; time-to-result p95 ≤ 5 phút trong cao điểm, ≤ 30 giây khi hàng đợi rỗng. |

## 1. Nhiệm vụ 1 – Component & Connector View

![C&C View luồng ghi âm](diagrams/cc_view.png)

Mã nguồn: [`diagrams/cc_view.puml`](diagrams/cc_view.puml).

### 1.1. Components

| Component | Công nghệ | Trách nhiệm lúc runtime | Liên hệ Lab 2 |
|---|---|---|---|
| WebClient | SPA trên trình duyệt | Ghi âm (MediaRecorder, `.webm`), gửi tệp, hỏi trạng thái, hiển thị văn bản để bác sĩ xác nhận. | Web Client (SPA) |
| APIGateway | Nginx (TLS, giới hạn kích thước) + WebUIController | Xác thực JWT, kiểm tra tệp, ghi tệp vào File Storage, tạo bản ghi `audio_job`, publish thông điệp, trả `202`. Phục vụ `GET /audio/{id}/status`. | WebUIController |
| MessageQueue | RabbitMQ 3.13 | Giữ công việc bền vững (`durable` queue, `delivery_mode = 2`), phân phối cho worker, chuyển công việc lỗi sang `stt.jobs.dlq`. | Job Queue (parse-jobs) – thêm hàng đợi `stt.jobs` |
| TranscriptionWorker ×N | Python + Faster-Whisper (large-v3, int8) | Nhận công việc, chạy Whisper trên GPU, che PII bằng PIIRedactor (in-process), ghi kết quả, `ack`/`nack`. | Cùng vai trò worker với RecordParser |
| Database | PostgreSQL 16 | Bảng `audio_job(id, record_id, status, attempt, transcript, transcript_redacted, error)`; nguồn sự thật cho trạng thái. | PostgreSQL |
| File Storage | Ổ đĩa nội bộ | Lưu tệp âm thanh gốc; chỉ đường dẫn đi qua hàng đợi. | File Storage |

### 1.2. Ports và Connectors

Port là điểm giao tiếp thuộc về **một** component; connector là kênh nối **hai** port và mang giao thức. Phân biệt như vậy để thấy rằng thay RabbitMQ bằng broker khác chỉ đổi connector AMQP, còn port `p_amqp_pub` của gateway vẫn giữ hợp đồng "publish một job".

| Port | Thuộc component | Vai trò | Giao thức |
|---|---|---|---|
| `p_http` | WebClient | gửi yêu cầu (required) | HTTPS / REST |
| `p_rest` | APIGateway | nhận yêu cầu (provided) | HTTPS / REST |
| `p_amqp_pub` | APIGateway | publish công việc | AMQP 0-9-1 |
| `p_sql` | APIGateway, TranscriptionWorker | truy vấn CSDL | SQL qua TCP 5432 |
| `p_consume` | TranscriptionWorker | nhận công việc | AMQP 0-9-1 |

| Connector | Nối | Kiểu | Đồng bộ? | Ghi chú |
|---|---|---|---|---|
| C1 HTTPS/REST | `p_http` ⇄ `p_rest` | Request/reply | Đồng bộ, nhưng chỉ kéo dài tới lúc ghi nhận (≤ 200 ms) | `POST /audio`, `GET /audio/{id}/status` |
| C2 AMQP publish | `p_amqp_pub` → MessageQueue | Publish | Bất đồng bộ (có publisher confirm) | Thông điệp chỉ chứa `job_id` và đường dẫn tệp |
| C3 AMQP consume | MessageQueue → `p_consume` (×N) | Competing consumers | Bất đồng bộ | `prefetch = 1`: mỗi worker giữ tối đa 1 job chưa ack |
| C4 ack/nack | Worker ⇢ MessageQueue | Tín hiệu điều khiển | Bất đồng bộ | `nack(requeue=false)` đưa job sang hàng đợi retry có TTL |
| C5 SQL | `p_sql` ⇄ Database | Request/reply | Đồng bộ | Truy vấn tham số hóa (QA-02) |

### 1.3. Concurrency

Nhiều TranscriptionWorker cùng lắng nghe `stt.jobs` theo mẫu *competing consumers*: RabbitMQ giao mỗi thông điệp cho đúng một worker. `prefetch = 1` khiến worker đang bận không bị dồn thêm việc, nên công việc tự cân bằng về worker rảnh. Số worker mặc định là 3, vì cả 3 dùng chung GPU với LLM (TC-02). Thêm worker không làm GPU nhanh hơn, chỉ giúp tận dụng thời gian GPU rảnh giữa các lượt sinh token. Giới hạn này được ghi lại để Lab 5 xử lý bằng lập lịch GPU.

## 2. Nhiệm vụ 2 – Sequence Diagram bất đồng bộ

![Sequence ghi âm bất đồng bộ](diagrams/sequence_async.png)

Mã nguồn: [`diagrams/sequence_async.puml`](diagrams/sequence_async.puml).

Diễn giải các pha:

1. **Tiếp nhận (bước 1–9).** Gateway chỉ làm việc nhanh: kiểm tra, ghi một dòng `QUEUED`, publish thông điệp bền vững và chờ *publisher confirm* từ broker. Chỉ sau khi broker xác nhận đã ghi đĩa, gateway mới trả `202 Accepted`. Thứ tự này bảo đảm không có trường hợp bác sĩ nhận `202` mà công việc chưa thật sự nằm trong hàng đợi.
2. **Xử lý nền (bước 10–16).** Worker cập nhật `PROCESSING`, chạy Whisper, che PII rồi ghi kết quả. `basic.ack` được gửi **sau** khi đã ghi CSDL (at-least-once). Nếu worker chết giữa chừng, broker không nhận được ack và tự giao lại job cho worker khác.
3. **Ngoại lệ (bước 17–22).** Lỗi tạm thời (GPU hết bộ nhớ, timeout 120 s, tiến trình crash) dẫn tới `nack`. Job đi qua hàng đợi retry với backoff 5 s, 25 s rồi 125 s. Đến lần thứ 3 vẫn lỗi thì job vào `stt.jobs.dlq`, trạng thái đổi sang `FAILED` và quản trị viên được cảnh báo. Vì giao lại có thể xảy ra, worker xử lý theo kiểu idempotent: `UPDATE … WHERE id = :job_id AND status <> 'DONE'`.
4. **Tra cứu trạng thái (bước 23–27).** WebClient hỏi `GET /audio/{id}/status` mỗi 2 giây (hoặc nhận SSE). Endpoint chỉ đọc PostgreSQL, không chạm tới hàng đợi hay GPU, nên rất rẻ.

## 3. Nhiệm vụ 3 – Phân tích hiệu năng: REST đồng bộ và hàng đợi bất đồng bộ

> Mọi số liệu trong mục này là **GIẢ ĐỊNH (SYNTHETIC)**, ước lượng từ các tham số sau: tệp trung bình 3 phút; Faster-Whisper large-v3 int8 trên RTX 4090 mất khoảng 15 giây cho một tệp khi GPU còn phục vụ LLM; 3 worker chung GPU cho thông lượng khoảng 2,2 lần một worker; máy chủ ứng dụng có 16 luồng xử lý; Nginx timeout 60 giây. Chưa đo trên hệ thống thật.

Với REST đồng bộ, yêu cầu `POST /audio` chỉ trả về khi Whisper chạy xong. Mỗi yêu cầu giữ một luồng của máy chủ ứng dụng suốt thời gian xử lý (**blocked thread**). Khi 30 bác sĩ gửi trong một phút, 16 luồng bị chiếm hết sau vài giây. Các yêu cầu sau phải chờ ở hàng đợi accept của Nginx. GPU chỉ hoàn thành khoảng 9 tệp trong 60 giây đầu, nên phần lớn yêu cầu còn lại vượt mốc timeout 60 giây và nhận `504`. Tệ hơn, các yêu cầu khác như hỏi đáp RAG hay tra cứu bệnh án cũng phải tranh 16 luồng đó. Một luồng xử lý chậm vì thế kéo chậm cả hệ thống. Khi trình duyệt tự gửi lại sau `504`, tải còn tăng thêm, ngược với điều cần làm lúc quá tải. Hệ thống không có **backpressure**, chỉ có lỗi.

Với hàng đợi bất đồng bộ, cần tách hai thước đo mà REST đồng bộ gộp làm một. **Time-to-acknowledge** là thời gian bác sĩ chờ tới khi hệ thống xác nhận đã nhận việc. Thời gian này chỉ gồm kiểm tra, ghi một dòng và publish, khoảng 100–150 ms, và không phụ thuộc tải GPU. **Time-to-result** là thời gian tới khi có văn bản, bằng **queue latency** (thời gian nằm trong hàng đợi) cộng thời gian xử lý. Queue latency tăng khi có cao điểm, nhưng bác sĩ không phải ngồi chờ: họ tiếp tục khám bệnh nhân kế tiếp rồi quay lại xác nhận văn bản sau.

Hàng đợi không làm GPU nhanh hơn. **Throughput** của cả hai kiến trúc đều bị chặn trên bởi GPU, khoảng 0,15 tệp/giây với 3 worker. Hàng đợi chỉ "là phẳng" cao điểm: 30 tệp đến trong 60 giây được xử lý dần trong khoảng 3,5 phút thay vì làm sập máy chủ. **Concurrency** được kiểm soát bằng số worker và `prefetch`, thay vì bằng số kết nối HTTP mà người dùng mở. Backpressure được thiết kế rõ ràng: hàng đợi `stt.jobs` đặt `x-max-length = 500` và `overflow = reject-publish`. Khi đầy, gateway trả `503` kèm `Retry-After` thay vì nhận việc rồi để mất.

| Chỉ số (cao điểm 30 tệp / 60 s) – SYNTHETIC | REST đồng bộ | Hàng đợi bất đồng bộ |
|---|---|---|
| Time-to-acknowledge p95 | = time-to-result; khoảng 21/30 yêu cầu vượt 60 s → `504` | 0,15 s (`202 Accepted`) |
| Time-to-result p95 | Không xác định (khoảng 70% yêu cầu thất bại) | khoảng 205 s (3 worker, 6,8 s/tệp hiệu dụng) |
| Luồng máy chủ bị chặn lúc cao điểm | 16/16 (bão hòa) | 0 (mỗi yêu cầu giữ luồng khoảng 0,15 s) |
| Ảnh hưởng tới API khác (hỏi đáp RAG) | Bị nghẽn chung pool luồng | Không ảnh hưởng |
| Tỉ lệ công việc mất khi worker crash | 100% yêu cầu đang chạy | 0% (không ack → giao lại; retry ≤ 3 → DLQ) |
| Throughput tối đa | ≤ 0,15 tệp/s trên lý thuyết; 16 lời gọi Whisper cùng lúc dễ làm GPU hết bộ nhớ | khoảng 0,15 tệp/s (3 worker, ổn định) |
| Backpressure | Không có (client gửi lại làm tăng tải) | `x-max-length = 500` → `503 Retry-After` |

Kết luận: với QA-04, kiến trúc bất đồng bộ đáp ứng time-to-acknowledge ≤ 200 ms và "0 công việc bị mất", còn REST đồng bộ không đáp ứng được trên một GPU dùng chung. Cái giá phải trả là độ phức tạp vận hành: thêm broker cần giám sát, phải làm worker idempotent, phải có giao diện theo dõi trạng thái, và văn bản chỉ có sau vài phút vào giờ cao điểm. Với ghi âm khám bệnh thì chấp nhận được, vì bác sĩ không cần kết quả ngay. Riêng hỏi đáp RAG (QA-01) vẫn phải đồng bộ và stream token, nên không đưa vào hàng đợi này.

## 4. Legend

| Ký hiệu | C&C View | Sequence Diagram |
|---|---|---|
| Component (hình chữ nhật có biểu tượng) | Tiến trình chạy độc lập lúc runtime | – |
| Port (ô vuông nhỏ trên viền) | Điểm giao tiếp của component, có giao thức | – |
| Connector (đường nối hai port) | Kênh tương tác, nhãn ghi giao thức | – |
| Hàng đợi | Connector bất đồng bộ có bộ đệm (RabbitMQ) | Participant kiểu queue |
| Mũi tên liền hai chiều | Request/reply đồng bộ | – |
| Mũi tên liền một chiều | Publish/consume bất đồng bộ, ghi tệp | Thông điệp gọi (call) |
| Mũi tên nét đứt | Tín hiệu ack/nack | Thông điệp trả về (return) |
| Thanh kích hoạt | – | `activate`/`deactivate`: participant đang xử lý |
| `alt` / `loop` | – | Nhánh điều kiện / vòng lặp polling |
| Số thứ tự | – | `autonumber`, thứ tự thông điệp |

## 5. Nhất quán với các lab khác

- Tên component giữ nguyên Lab 2: APIGateway là lớp Nginx đặt trước WebUIController; TranscriptionWorker là worker cùng kiểu với RecordParser và dùng lại PIIRedactor in-process (BC-04).
- Bảng `audio_job` bổ sung vào lược đồ PostgreSQL của Lab 2; `transcript_redacted` là bản duy nhất được đưa vào pipeline RAG.
- Rủi ro tranh chấp GPU (TC-02) giữa Whisper và LLM được chuyển sang Lab 5 (lập lịch và gom lô trên LLM Serving Gateway).
