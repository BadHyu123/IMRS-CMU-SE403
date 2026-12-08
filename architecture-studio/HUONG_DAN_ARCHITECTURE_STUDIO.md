# Nhập Lab 1 & Lab 2 vào Architecture Studio

Toàn bộ dữ liệu được sinh tự động bằng `build_imrs.py`, không cần gõ tay.

## 1. Mở project (≈ 1 phút)

1. **Đóng Architecture Studio** (nếu tool đang mở, nó có thể ghi đè file khi thoát).
2. Chạy `python build_imrs.py` (đã chạy sẵn một lần; chỉ cần chạy lại khi sửa dữ liệu).
3. Mở `ArchitectureStudio.exe` → **File > Open Project** → `D:\Document\Lab\IMRS\IMRS.asproj`.

## 2. Những gì đã có trong project

**Architectural Drivers (Lab 1):**
- 4 Use Case Entities, 3 Use Cases.
- 3 QAS đủ 6 thành phần.
- 4 Technical Constraints, 4 Business Constraints.

**Design > Dynamic (Lab 2):**

| View | Nội dung |
|---|---|
| System Context Diagram | Group *Mạng nội bộ bệnh viện*; IMRS ở giữa, 3 tác nhân (Object), 4 hệ thống ngoài (Component/Process/Data Store) và Internet nằm ngoài ranh giới. Quan hệ request/reply dùng kiểu `Request-Reply` (hai đầu mũi tên); cảnh báo dùng `Event`; đường ra Internet dùng `Blocked` (nét đứt đỏ). Khớp với `diagrams/system_context.puml` |
| C&C View | 4 Group theo tầng (Client, Application, AI serving, Data); 17 thành phần runtime. 17 connector `Request-Reply` (hai chiều), 1 `Failover` (hai chiều, nét đứt), 4 `Data Flow` (ghi tệp, publish/consume, upsert) và 1 `Event`. Khớp với `diagrams/cc_view.puml` |

**Design > Static (Lab 2):**

| View | Nội dung |
|---|---|
| Layered View | 4 Group (layer); 7 Module + 2 Data Store; 11 quan hệ `Uses`, chỉ đi xuống hoặc nằm trong cùng lớp |
| Record Parser Class Diagram | 13 Class. Provides = thành viên `+`, Requires = thành viên `-`. Quan hệ ghi rõ «dependency», «composition», «aggregation», «realization» kèm bội số |
| Data Model | Patient, MedicalRecord, AILog. Provides = danh sách cột, Requires = khóa ngoại. Quan hệ ghi bội số |
| Database Schema | 2 Group (PostgreSQL, Qdrant); 9 bảng + 2 collection. Provides = cột đọc từ `diagrams/database.puml`, Requires = khóa ngoại; liên kết sang Qdrant dùng `Depends On` (nét đứt, liên kết logic) |

Mỗi view đều đã điền sẵn:
- **Rationale**: thuyết minh Modifiability.
- **Element/Relationship Catalog**: trách nhiệm của từng phần tử và quan hệ.

**Liên kết giữa view và driver:**
- Chuỗi phân rã (*decompose*): `IMRS` (SCD) → Layered View → `RecordParser` → Record Parser Class Diagram, và `PostgreSQL` (Layered View) → Database Schema. Chuột phải → *Open child View*.
- Có 16 mapping Non-Hierarchy, ví dụ thành phần C&C ↔ module cùng tên ở Layered View, bảng Data Model ↔ bảng Database Schema.
- 65 phép gán driver vào phần tử. Kiểm tra bằng **Tools > Architectural Drivers Traceability Matrix**.

## 3. Việc còn lại trong tool

1. Mở từng view, kéo chỉnh vị trí cho đẹp nếu cần. Các mũi tên là đường thẳng; kéo vào giữa mũi tên để tạo điểm uốn.
2. **File > Export Architecture Document** để xuất `.docx` nộp bài.

## Ghi chú

- Palette Static mặc định chỉ có 2 kiểu đường nối: `Uses` (nét liền) và `Depends On` (nét đứt). Tool không có đầu mũi tên tam giác rỗng hay thoi rỗng. Vì vậy:
  - dependency và realization dùng nét đứt;
  - association, composition và aggregation dùng nét liền;
  - loại UML được ghi trong tên quan hệ.
- `build_imrs.py` **ghi đè** `IMRS.asproj` và 6 file view. Nếu đã chỉnh vị trí hay sửa nội dung trong tool thì đừng chạy lại script. Bản sao lưu project cũ nằm ở `IMRS.asproj.bak`.
- Kiểu quan hệ `Request-Reply`, `Failover`, `Blocked` là **custom type** (perspective Dynamic), xem ở **Custom Types > Manage Custom Types**. Icon palette nằm trong `images/Dynamic/`.
- `views/SCD.asview` là view thử bạn tạo, project không còn dùng tới. Có thể xóa. View SCD thật nằm ở `views/SystemContextDiagram.asview`.
- Ảnh PlantUML của SCD: `diagrams/system_context.png`. Ảnh được render bằng server plantuml.com, giống các ảnh khác trong thư mục.
- Nếu tool báo lỗi khi mở: lấy file mới nhất trong thư mục `log` của Architecture Studio (thường là `architecturestudio0.log`) gửi lại để sửa script.
