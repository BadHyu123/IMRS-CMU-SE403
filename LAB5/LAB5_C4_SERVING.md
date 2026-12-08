# LAB 5 – AI-Assisted Architecture Diagramming: C4 Model và chiến thuật phục vụ LLM

**Hệ thống:** Intelligent Medical Record System (IMRS)  
**Môn học:** CMU-SE 403 – Kiến trúc và Thiết kế Phần mềm (tích hợp AI/ML)  
**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907

Từ Lab 5, dịch vụ LLM nội bộ (E-04 ở Lab 1–2) được đưa vào ranh giới IMRS dưới dạng phân hệ **LLM Serving**: một gateway điều phối, một engine chính trên GPU và một engine dự phòng trên CPU. Hai driver chính là QA-01 (TTFT p95 ≤ 2,0 s với 100 bác sĩ) và QA-03 (phát hiện lỗi ≤ 3 s, chuyển dự phòng ≤ 5 s).

## 1. Nhiệm vụ 1 – Ánh xạ chiến thuật kiến trúc

Tên chiến thuật theo Bass, Clements, Kazman – *Software Architecture in Practice*, 4th ed. (SEI).

| # | Kỹ thuật trong IMRS | Tên chiến thuật (giáo trình) | Nhóm | ASR | Thành phần chịu trách nhiệm | Tác động phụ / trade-off |
|---|---|---|---|---|---|---|
| T1 | Dynamic batching | *Schedule Resources* + *Increase Efficiency of Resource Usage* | Performance – Manage Resources | QA-01 | BatchScheduler | Yêu cầu đến sớm phải chờ tối đa `MAX_WAIT_TIME` |
| T2 | Rate limiting 20 yêu cầu/phút/bác sĩ | *Manage Work Requests* | Performance – Control Resource Demand | QA-01, QA-02 | RateLimiter, Nginx | Người dùng bị từ chối (`429`) khi hỏi dồn dập |
| T3 | Response cache theo (vai trò, khoa, prompt) | *Maintain Multiple Copies of Data* | Performance – Manage Resources | QA-01 | ResponseCache, Redis | Có thể trả câu trả lời cũ khi phác đồ vừa đổi; cần xóa cache khi re-index |
| T4 | Hàng đợi có giới hạn 64 | *Bound Queue Sizes* | Performance – Manage Resources | QA-01 | BatchScheduler | Quá tải thì trả `503` thay vì phục vụ chậm |
| T5 | Ưu tiên hỏi đáp hơn tác vụ nền | *Prioritize Events* | Performance – Control Resource Demand | QA-01, QA-04 | RequestRouter | Tác vụ NER/STT nền chậm hơn vào giờ cao điểm |
| T6 | Heartbeat 1 s, timeout token đầu 1 s | *Monitor / Heartbeat* | Availability – Detect Faults | QA-03 | Primary LLM Worker, CircuitBreaker | Ngưỡng quá chặt gây mở circuit nhầm khi GPU chỉ bận |
| T7 | Circuit breaker Closed/Open/Half-Open | *Exception Detection* + *Removal from Service* (tạm thời) | Availability – Detect / Prevent Faults | QA-03 | CircuitBreaker | Thêm trạng thái cần kiểm thử; cooldown sai làm "nhấp nháy" |
| T8 | Engine CPU luôn chạy sẵn | *Redundant Spare* (warm spare) | Availability – Recover from Faults | QA-03 | Fallback LLM Worker + Engine | Tốn RAM/CPU khi không dùng; mô hình 1,5B kém chính xác hơn |
| T9 | Trả lời kèm cờ `degraded` | *Degradation* | Availability – Recover from Faults | QA-03 | CircuitBreaker, Web App | Bác sĩ nhận câu trả lời kém hơn, cần cảnh báo rõ |
| T10 | Bắt lỗi engine, trả lỗi có cấu trúc | *Exception Handling* | Availability – Recover from Faults | QA-03 | Primary/Fallback LLM Worker | Mã xử lý lỗi nhiều hơn |

## 2. Nhiệm vụ 2 – Bộ sơ đồ C4 (C4-PlantUML)

### 2.1. Level 1 – System Context

![C4 L1](diagrams/c4_level1_context.png)

[`diagrams/c4_level1_context.puml`](diagrams/c4_level1_context.puml). Bệnh nhân là tác nhân bên ngoài, không đăng nhập. Mũi tên đỏ nét đứt hướng **từ IMRS ra Internet** để nói rõ luồng bị cấm là luồng dữ liệu *đi ra* (TC-03, BC-04).

### 2.2. Level 2 – Container

![C4 L2](diagrams/c4_level2_container.png)

[`diagrams/c4_level2_container.puml`](diagrams/c4_level2_container.puml). Bảy container chính theo đề: Web App, API Gateway, IMRS Backend, LLM Serving Gateway, Qdrant, PostgreSQL 16, RabbitMQ; thêm Primary/Fallback LLM Engine, AI Workers và Redis để thấy rõ nơi chạy mô hình.

### 2.3. Level 3 – Component của LLM Serving Gateway

![C4 L3](diagrams/c4_level3_component.png)

[`diagrams/c4_level3_component.puml`](diagrams/c4_level3_component.puml). Tám component: `RequestRouter`, `RateLimiter`, `ResponseCache`, `BatchScheduler`, `CircuitBreaker`, `Primary LLM Worker`, `Fallback LLM Worker`, `MetricsExporter`.

### 2.4. Rà soát sơ đồ do AI sinh

| # | Tiêu chí | Lỗi trong bản AI sinh | Đã sửa |
|---|---|---|---|
| 1 | Đúng cấp độ trừu tượng | L2 có cả `RateLimiter`, `CircuitBreaker` (là component, thuộc L3) | Chuyển xuống L3 |
| 2 | Có legend | Thiếu `SHOW_LEGEND()` | Bổ sung ở cả 5 sơ đồ |
| 3 | Mỗi quan hệ có nhãn và công nghệ | Nhiều `Rel` chỉ ghi "uses" | Ghi hành động + giao thức, cổng |
| 4 | Request/response gộp thành một mũi tên | Hai mũi tên ngược chiều chồng nhau | Dùng `BiRel` |
| 5 | Ràng buộc air-gapped thể hiện đúng | Mũi tên Internet → IMRS (hướng vào) | Đổi hướng IMRS → Internet, nét đứt đỏ, ghi "KHÔNG có luồng" |
| 6 | Nhất quán tên với Lab 2–4 | Dùng `ChatService`, `VectorStore` | Đổi về `QueryOrchestrator`, Qdrant, `VectorDBConnector` |

## 3. Nhiệm vụ 3 – Kịch bản lỗi và triển khai

### 3.1. Sequence Circuit Breaker

![Circuit breaker](diagrams/sequence_circuit_breaker.png)

[`diagrams/sequence_circuit_breaker.puml`](diagrams/sequence_circuit_breaker.puml). Sau 3 lần timeout 1 giây liên tiếp (≤ 3 s, đúng QA-03), circuit chuyển sang **Open**. Yêu cầu đang chờ và yêu cầu mới đi sang engine CPU, phản hồi mang cờ `degraded`. Sau 30 giây cooldown, circuit sang **Half-Open** và gửi đúng một yêu cầu thăm dò: thành công thì về **Closed**, thất bại thì Open lại với cooldown tăng dần (60 s, 120 s…) để không dội tải vào GPU vừa khởi động lại.

### 3.2. Deployment View

![Deployment](diagrams/deployment_view.png)

[`diagrams/deployment_view.puml`](diagrams/deployment_view.puml). Năm node trong VLAN y tế; tường lửa chặn mọi kết nối ra ngoài. Hai quyết định đáng chú ý:

- **Fallback LLM Engine đặt trên App Node, không đặt trên GPU Node.** Nếu đặt cùng GPU Node, sự cố phần cứng hay mất điện của node đó làm hỏng cả engine chính lẫn dự phòng, và *Redundant Spare* mất tác dụng.
- **Model & Prompt Registry trên Ops Node** nhận trọng số mô hình qua ổ đĩa đã quét mã độc, vì không có đường tải về từ Internet (TC-03). Đây là nền cho vòng đời LLMOps ở Lab 7.

## 4. Nhiệm vụ 4 – Ước lượng năng lực và đánh đổi độ trễ – thông lượng

Bảng tính: [`capacity_estimation.xlsx`](capacity_estimation.xlsx). Tất cả ô kết quả đều là công thức Excel, nên khi đổi tham số ở cột B thì toàn bảng tự tính lại.

**Giả định (SYNTHETIC):** λ = 100 bác sĩ / 30 s = 3,33 req/s; thời gian xử lý một lô (prefill khoảng 1.500 token + token đầu) S(b) = 0,40 × (1 + 0,15(b − 1)) giây; truy xuất RAG 0,30 s (mức trần của QA-01); `MAX_WAIT_TIME` = 50 ms. Thời gian chờ hàng đợi xấp xỉ M/D/1: Wq ≈ ρ·S / (2(1 − ρ)).

| Lô b | S(b) (s) | μ = b/S (req/s) | ρ = λ/μ | Đáp ứng tải? | Wq (s) | TTFT ước lượng (s) | QA-01 (≤ 2,0 s) |
|---|---|---|---|---|---|---|---|
| 1 | 0,400 | 2,50 | 1,33 | Không – hàng đợi tăng vô hạn | ∞ | ∞ | KHÔNG ĐẠT |
| 4 | 0,580 | 6,90 | 0,48 | Có | 0,271 | 1,201 | ĐẠT |
| 8 | 0,820 | 9,76 | 0,34 | Có | 0,213 | 1,383 | ĐẠT |

**Kiểm tra tay hai dòng:**

- b = 1: S = 0,40 s → μ = 1/0,40 = 2,5 req/s → ρ = 3,33/2,5 = **1,33** > 1. Mỗi giây có thêm khoảng 0,83 yêu cầu dồn lại, nên sau 10 phút hàng đợi có khoảng 500 yêu cầu.
- b = 4: S = 0,40 × 1,45 = 0,58 s → μ = 4/0,58 = 6,90 req/s → ρ = 3,33/6,90 = **0,483**; Wq = 0,483 × 0,58 / (2 × 0,517) = 0,271 s; TTFT = 0,30 + 0,05 + 0,271 + 0,58 = **1,20 s**.

**Kiểm chứng bằng mô phỏng.** [`scripts/simulate_dynamic_batching.py`](scripts/simulate_dynamic_batching.py) mô phỏng 1 giờ cao điểm với đến theo Poisson. Script dùng mô phỏng sự kiện rời rạc thay cho `asyncio.sleep` vì đồng hồ của asyncio trên Windows có sai số khoảng 15 ms, làm hỏng phép đo khi rút ngắn thời gian.

```text
MAX_BATCH  MAX_WAIT  rho(b)  lô TB  GPU%  TTFT p50     p95     p99  QA-01
        1      50ms    1.33   1.00  100%   619.29s 1183.28s 1240.71s  KHÔNG ĐẠT
        4       1ms    0.48   1.71   87%     0.97s   1.28s   1.44s  ĐẠT
        4      50ms    0.48   1.76   85%     0.97s   1.27s   1.43s  ĐẠT
        4     500ms    0.48   2.56   65%     1.19s   1.34s   1.46s  ĐẠT
        8       1ms    0.34   1.72   87%     0.97s   1.27s   1.39s  ĐẠT
        8      50ms    0.34   1.76   85%     0.97s   1.26s   1.38s  ĐẠT
        8     500ms    0.34   2.69   63%     1.21s   1.44s   1.50s  ĐẠT
Tải tăng gấp đôi khoảng 195 bác sĩ (lambda = 6,5 req/s), MAX_WAIT = 50 ms:
  MAX_BATCH=4: lô TB 3.72, GPU 100%, TTFT p95 4.88s  KHÔNG ĐẠT
  MAX_BATCH=8: lô TB 3.77, GPU 99%, TTFT p95 1.67s  ĐẠT
```

Mô phỏng xác nhận bảng tính ở hai điểm: lô 1 không đáp ứng, lô 4 và lô 8 đều đạt. Mô phỏng còn cho thấy một điều bảng tính bỏ sót. Công thức ρ = λ/μ(b) giả định lô luôn đầy, nhưng thực tế lô trung bình chỉ khoảng 1,8 yêu cầu, nên GPU bận 85% chứ không phải 34%. Biên dư thật mỏng hơn bảng tính, và đó là lý do ADR-0003 chọn lô 8 dù lô 4 đã đạt.

**Sensitivity point – `MAX_WAIT_TIME`.** Đây là tham số mà thay đổi nhỏ làm đổi rõ một thuộc tính chất lượng.

- Tăng lên **500 ms**: lô trung bình tăng (1,76 lên 2,69), GPU nhàn hơn (85% xuống 63%), nhưng TTFT p50 tăng khoảng 0,24 s. Mỗi yêu cầu đến lúc hàng đợi rỗng phải chờ đủ 500 ms dù GPU đang rảnh. Đổi độ trễ lấy hiệu suất GPU là không đáng khi GPU chưa phải nút cổ chai.
- Giảm xuống **1 ms**: ở 100 bác sĩ, kết quả gần như bằng 50 ms, vì khi GPU bận thì hàng đợi tự tích lũy và lô vẫn được gom. Khác biệt chỉ lộ ra khi tải vừa phải: lô gần như luôn bằng 1, GPU làm việc kém hiệu quả, và tác vụ nền (T5) không còn chỗ chen vào.

**Trade-off point – `MAX_BATCH_SIZE`.** Lô lớn hơn tăng thông lượng tối đa (μ từ 6,9 lên 9,8 req/s) nhưng làm từng lượt chạy dài hơn (S từ 0,58 lên 0,82 s) và tốn KV-cache hơn trên 24 GB VRAM dùng chung. Ở 100 bác sĩ, lô 4 và lô 8 cho kết quả gần như nhau. Khi tải gấp đôi, lô 4 vỡ (p95 4,88 s) còn lô 8 vẫn đạt (1,67 s). Một tham số tác động cùng lúc lên Performance (độ trễ, thông lượng) và Availability (nguy cơ hết bộ nhớ GPU), nên đây là trade-off point theo nghĩa của ATAM.

## 5. Nhiệm vụ 5 – ADR-0003 và nhật ký AI

- [ADR-0003: Cấu hình Dynamic Batching cho LLM Serving Gateway](../adr/0003-cau-hinh-dynamic-batching.md): chọn `MAX_BATCH_SIZE = 8`, `MAX_WAIT_TIME = 50 ms`, hàng đợi tối đa 64.
- [`AI_LOG.md`](../AI_LOG.md): mục L5-01 đến L5-05.
