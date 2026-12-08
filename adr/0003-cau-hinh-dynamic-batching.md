# ADR-0003: Cấu hình Dynamic Batching cho LLM Serving Gateway

- **Trạng thái:** Accepted
- **Ngày:** 2026-11-09
- **Người quyết định:** Nguyễn Thế Huy
- **Liên quan:** QA-01, QA-03, TC-02, BC-01, ADR-0001

## Context

Toàn bộ suy luận LLM chạy trên một RTX 4090 (TC-02), không mua thêm GPU (BC-01). Giờ cao điểm có 100 bác sĩ, mỗi người hỏi khoảng 30 giây một lần, tức λ = 3,33 yêu cầu/giây. Mục tiêu là TTFT p95 ≤ 2,0 giây (QA-01). Đo giả định cho thấy xử lý từng yêu cầu riêng lẻ (lô 1) mất 0,40 giây, nên GPU chỉ phục vụ được 2,5 yêu cầu/giây và ρ = 1,33 > 1: hàng đợi tăng vô hạn. Gom nhiều yêu cầu vào một lượt chạy GPU làm tăng thông lượng, nhưng yêu cầu đến trước phải chờ lô đầy, nên tăng độ trễ. Cần chọn hai tham số `MAX_BATCH_SIZE` và `MAX_WAIT_TIME`, cùng giới hạn hàng đợi.

## Decision

LLM Serving Gateway dùng `BatchScheduler` với cấu hình:

| Tham số | Giá trị | Lý do |
|---|---|---|
| `MAX_BATCH_SIZE` | **8** | Lô 4 đã đủ cho 100 bác sĩ, nhưng khi tải gấp đôi (λ = 6,5) chỉ lô 8 còn giữ TTFT p95 ≤ 2 s (1,67 s so với 4,88 s của lô 4) |
| `MAX_WAIT_TIME` | **50 ms** | Tải thấp: cộng thêm tối đa 50 ms vào TTFT. Cao điểm: hàng đợi tự gom lô nên 50 ms gần như không được dùng tới |
| Hàng đợi tối đa | **64** yêu cầu | *Bound Queue Sizes*: vượt mức thì trả `503 Retry-After: 2` thay vì để TTFT của mọi người cùng tăng |
| Ưu tiên | hỏi đáp tương tác > tác vụ nền | *Prioritize Events*: NER/tóm tắt nền chỉ được lấy chỗ trống trong lô |

vLLM bên dưới vẫn dùng continuous batching ở mức token. `BatchScheduler` kiểm soát việc *nhận vào* để giữ hàng đợi có giới hạn và đo được, còn vLLM tối ưu việc *sinh token*.

## Alternatives

- **Không gom lô (lô 1):** đơn giản nhất nhưng ρ = 1,33, không đáp ứng tải. Loại.
- **`MAX_BATCH_SIZE = 4`:** đạt QA-01 ở 100 bác sĩ (p95 1,27 s) nhưng không còn dư địa: tải gấp đôi thì p95 lên 4,88 s. Loại vì bệnh viện có thể mở thêm khoa.
- **`MAX_WAIT_TIME = 500 ms`:** lô trung bình lớn hơn (2,7 so với 1,8) và GPU nhàn hơn (63% so với 85%), nhưng TTFT p50 tăng thêm khoảng 0,24 s cho mọi yêu cầu lúc vắng. Chỉ có lợi khi GPU là nút cổ chai thật sự. Loại.
- **`MAX_WAIT_TIME = 1 ms`:** ở tải 100 bác sĩ cho kết quả gần như bằng 50 ms. Lúc tải thấp, lô gần như luôn có kích thước 1, làm mất hiệu quả GPU cho các tác vụ nền chen vào. Giữ 50 ms vì chi phí độ trễ nhỏ.

## Consequences

### Tích cực

- Đáp ứng QA-01 với biên dư: mô phỏng p95 1,26 s ở 100 bác sĩ, 1,67 s ở 195 bác sĩ.
- Hàng đợi có giới hạn, nên quá tải biểu hiện bằng `503` rõ ràng, có thể đo được, thay vì mọi người cùng chậm.
- Các tham số có thể chỉnh lúc chạy qua biến môi trường mà không phải sửa mã.

### Tiêu cực (sinh viên tự phân tích)

- `MAX_WAIT_TIME` là **sensitivity point**: tăng lên 500 ms làm tăng TTFT của mọi yêu cầu lúc vắng; giảm về 1 ms thì lúc tải vừa phải lô quá nhỏ và tác vụ nền bị dồn lại.
- `MAX_BATCH_SIZE` là **trade-off point** giữa độ trễ và thông lượng: lô 8 tăng S(b) từ 0,58 s lên 0,82 s, nên lúc lô đầy thì từng yêu cầu chậm hơn để đổi lấy sức chứa.
- Lô lớn cần nhiều KV-cache hơn. Với 24 GB dùng chung với embedding, NER và Whisper (khoảng 8 GB), có nguy cơ hết bộ nhớ GPU khi gặp prompt dài. Phải giới hạn `max_model_len = 4096` và đặt `gpu_memory_utilization = 0.6` cho vLLM.
- Các số liệu S1 = 0,40 s và α = 0,15 là **giả định**. Phải đo lại trên GPU thật trong tuần đầu kiểm thử lâm sàng (BC-02) rồi cập nhật bảng tính.
