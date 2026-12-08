# LAB 2 – Static Structural Modeling: Modular & Layered Architectures with PlantUML

**Hệ thống:** Intelligent Medical Record System (IMRS)
**Sinh viên:** Nguyễn Thế Huy – **MSSV:** 29211158907

> Render lại ảnh: `java -jar plantuml.jar diagrams/*.puml` hoặc dán code vào <https://www.plantuml.com/plantuml>

## 1. System Context Diagram (SCD)

Xác định ranh giới của IMRS: tác nhân và hệ thống ngoài nào tương tác với hệ thống, qua kênh nào. Đây là điểm xuất phát; IMRS được phân rã tiếp trong Layered View (mục 2).

![System Context Diagram](diagrams/system_context.png)

```plantuml
@startuml
title IMRS - System Context Diagram
skinparam shadowing false
skinparam defaultFontName Arial
skinparam actorStyle awesome
skinparam nodesep 50
skinparam ranksep 80
skinparam rectangle {
  BackgroundColor<<system>> #1168BD
  FontColor<<system>> #FFFFFF
  BorderColor<<system>> #0B4884
  BackgroundColor<<external>> #EEEEEE
}
skinparam database {
  BackgroundColor<<external>> #EEEEEE
}

rectangle "Mạng nội bộ bệnh viện (on-premise – TC-01)" as hospital #line.dashed {
  actor "Quản trị viên CNTT (E-03)" as admin
  actor "Bác sĩ (E-01)" as doctor
  actor "Bệnh nhân (E-02)\n<i>chủ thể dữ liệu PII</i>" as patient
  rectangle "**Intelligent Medical Record System (IMRS)**\n\nLưu bệnh án, trích xuất NER,\nche PII, hỏi đáp phác đồ (RAG)" as imrs <<system>>
  rectangle "**Kênh cảnh báo nội bộ**\nemail / dashboard" as alert <<external>>
  rectangle "**Dịch vụ LLM nội bộ (E-04)**\n1× RTX 4090 + mô hình dự phòng CPU" as llm <<external>>
  database "**Kho tài liệu phác đồ**" as guide <<external>>
  rectangle "**Hệ thống định danh bệnh viện**\nSSO/LDAP" as idp <<external>>
}
cloud "Internet /\ndịch vụ AI đám mây" as internet

' Quy ước: <--> = request/reply (gửi yêu cầu, nhận dữ liệu trả về); --> = chỉ gửi đi
doctor <-right-> patient : khám bệnh /\nkhai thông tin bệnh
doctor <-down-> imrs : tải bệnh án, đặt câu hỏi /\nthực thể y khoa, câu trả lời có trích dẫn\n[HTTPS, giọng nói]
admin <-down-> imrs : lệnh vận hành /\nnhật ký bảo mật, trạng thái\n[HTTPS]
imrs -down-> alert : cảnh báo tấn công / sự cố LLM
imrs <-down-> llm : prompt đã che PII /\ntoken stream\n[HTTP streaming]
imrs <-down-> guide : yêu cầu đồng bộ /\ntài liệu phác đồ
imrs <-down-> idp : thông tin đăng nhập /\nvai trò, quyền\n[LDAP/OIDC]
alert -up-> admin : thông báo
imrs -[#C62828,dashed]left-> internet : <color:#C62828>KHÔNG có luồng dữ liệu</color>\n<color:#C62828>(TC-03, BC-04)</color>

legend right
  |= Ký hiệu |= Ý nghĩa |
  | Hình người | Tác nhân con người |
  | Khối xanh đậm | Hệ thống đang thiết kế (IMRS) |
  | Khối xám / hình trụ | Hệ thống / kho dữ liệu bên ngoài |
  | Khung nét đứt | Ranh giới mạng nội bộ bệnh viện (TC-01) |
  | Đám mây | Bên ngoài ranh giới |
  | Mũi tên hai chiều | Request/reply (nhãn: gửi đi / nhận về) [giao thức] |
  | Mũi tên một chiều | Chỉ gửi đi (cảnh báo, thông báo) |
  | Mũi tên đứt đỏ | Luồng bị cấm (TC-03, BC-04) |
endlegend
@enduml
```

| Phần tử | Loại | Vai trò / tương tác với IMRS |
|---|---|---|
| Bác sĩ (E-01) | Người dùng | Tải bệnh án, xem thực thể y khoa, hỏi đáp phác đồ qua HTTPS/giọng nói (UC-01..03). |
| Quản trị viên CNTT (E-03) | Người dùng | Vận hành hệ thống, xem nhật ký bảo mật; nhận cảnh báo qua kênh nội bộ. |
| Bệnh nhân (E-02) | Tác nhân gián tiếp | Chủ thể dữ liệu PII; không thao tác trực tiếp. |
| Hệ thống định danh bệnh viện | Hệ thống ngoài | SSO/LDAP – IMRS xác thực và lấy vai trò người dùng (kiểm tra quyền phía máy chủ, QA-02). |
| Dịch vụ LLM nội bộ (E-04) | Hệ thống ngoài | Nhận prompt **đã che PII**, stream câu trả lời; có mô hình dự phòng CPU (QA-03). |
| Kho tài liệu phác đồ điều trị | Kho dữ liệu ngoài | Nguồn tài liệu IMRS đồng bộ và lập chỉ mục vector cho RAG (UC-03). |
| Kênh cảnh báo nội bộ | Hệ thống ngoài | Email/dashboard nhận cảnh báo tấn công, sự cố LLM. |
| Internet / AI đám mây | Ngoài ranh giới | **Không có luồng dữ liệu** – cấm bởi TC-03, BC-04 (nét đứt đỏ). |

Toàn bộ phần tử nằm trong khung *Mạng nội bộ bệnh viện* thể hiện ràng buộc triển khai on-premise (TC-01).

## 2. Nhiệm vụ 1 – Layered View

![Layered View](diagrams/layered_view.png)

```plantuml
@startuml
title IMRS - Layered View (Static Perspective)
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
skinparam defaultFontName Arial
skinparam package {
  BackgroundColor<<layer>> #F7F7F7
}

package "Presentation Layer" <<layer>> {
  [WebUIController] as WEB
  [SpeechInterface] as SPEECH
}

package "Business Logic Layer" <<layer>> {
  [QueryOrchestrator] as ORCH
  [PIIRedactor] as REDACT
  [RecordParser] as PARSER
}

package "Persistence Layer" <<layer>> {
  [RelationalDBConnector] as RDB
  [VectorDBConnector] as VDB
}

package "Database Layer" <<layer>> {
  database "PostgreSQL" as PG
  database "Qdrant" as QD
}

' Presentation -> Business (chỉ gọi xuống)
WEB -down-> PARSER : uploadRecord()
WEB -down-> ORCH : askQuestion()
SPEECH -down-> ORCH : askQuestion(transcript)

' Nội bộ Business Logic Layer
PARSER --> REDACT : redact(text)
ORCH --> REDACT : redact(context)

REDACT -[hidden]down- RDB
REDACT -[hidden]down- VDB

' Business -> Persistence
PARSER -down-> RDB : saveRecord()/saveEntities()
ORCH -down-> RDB : getPatientRecord()/logQuery()
ORCH -down-> VDB : searchTopK()
PARSER -down-> VDB : upsertEmbeddings()

' Persistence -> Database
RDB -down-> PG : SQL (JDBC/psycopg)
VDB -down-> QD : gRPC/REST

legend right
  |= Ký hiệu |= Ý nghĩa |
  | Mũi tên liền (-down->) | Phụ thuộc "allowed-to-use" một chiều từ lớp trên xuống lớp dưới |
  | Mũi tên trong cùng lớp | Gọi nội bộ giữa module cùng lớp (không vượt ranh giới lớp) |
  | Khối chữ nhật | Module / thành phần phần mềm |
  | Hình trụ | Hệ quản trị cơ sở dữ liệu |
  Không có mũi tên nào đi ngược lên lớp trên → không có vòng lặp phụ thuộc.
endlegend
@enduml
```

| Lớp | Module | Trách nhiệm |
|---|---|---|
| Presentation | WebUIController | Nhận HTTP từ web: tải bệnh án, gửi câu hỏi; xác thực phiên, kiểm tra đầu vào, trả kết quả dạng stream. |
| Presentation | SpeechInterface | Nhận câu hỏi giọng nói, chuyển thành văn bản rồi chuyển cho QueryOrchestrator. |
| Business Logic | RecordParser | Trích xuất văn bản từ PDF/ảnh, chạy NER, tạo MedicalEntities và lưu kết quả. |
| Business Logic | PIIRedactor | Phát hiện và che PII trong văn bản bệnh án và trong ngữ cảnh gửi sang LLM. |
| Business Logic | QueryOrchestrator | Điều phối hỏi đáp: kiểm tra quyền, truy xuất top-k, che PII, gọi LLM (circuit breaker sang mô hình dự phòng), ghi AILog. |
| Persistence | RelationalDBConnector | Đóng gói truy cập PostgreSQL bằng truy vấn tham số hóa (chống SQL Injection); quản lý giao dịch. |
| Persistence | VectorDBConnector | Đóng gói truy cập Qdrant: upsert embedding, tìm top-k có lọc metadata. |
| Database | PostgreSQL | Lưu bệnh nhân, bệnh án, thực thể, nhật ký truy vấn AI. |
| Database | Qdrant | Lưu vector embedding tài liệu phác đồ và bệnh án kèm metadata. |

## 3. Nhiệm vụ 2 – Class Diagram của RecordParser

![Class Diagram](diagrams/class_diagram.png)

```plantuml
@startuml
title Record Parser Class Model
skinparam classAttributeIconSize 0
skinparam shadowing false
skinparam defaultFontName Arial

enum FileType {
  PDF
  JPEG
  PNG
}

enum ParseStatus {
  UPLOADED
  PARSING
  PARSED
  FAILED
}

enum EntityType {
  DISEASE
  SYMPTOM
  DRUG
  DOSAGE
  PROCEDURE
  LAB_TEST
}

class PatientRecord {
  - recordId: String
  - patientId: String
  - rawText: String
  - fileType: FileType
  - storagePath: String
  - uploadedBy: String
  - uploadedAt: DateTime
  - status: ParseStatus
  + getSanitizedText(): String
  + getFileType(): FileType
  + updateStatus(status: ParseStatus): void
}

class RecordParser {
  - extractionEngine: String
  - confidenceThreshold: float
  - textExtractors: Map<FileType, ITextExtractor>
  - nerModel: INERModel
  - redactor: PIIRedactor
  + parseRecord(record: PatientRecord): MedicalEntities
  - extractText(record: PatientRecord): String
  - normalizeText(text: String): String
  - filterByConfidence(items: List<MedicalEntity>): List<MedicalEntity>
}

class MedicalEntities {
  - recordId: String
  - entitiesList: List<String>
  - confidenceScores: Map<String, float>
  - items: List<MedicalEntity>
  - extractedAt: DateTime
  + addEntity(entity: MedicalEntity): void
  + getByType(type: EntityType): List<MedicalEntity>
  + exportToJSON(): String
}

class MedicalEntity {
  - text: String
  - type: EntityType
  - startOffset: int
  - endOffset: int
  - confidence: float
  - normalizedCode: String
  + isAboveThreshold(threshold: float): boolean
}

class PIIRedactor {
  - patterns: List<String>
  - maskToken: String
  + redact(text: String): String
  + containsPII(text: String): boolean
}

interface ITextExtractor {
  + extractText(record: PatientRecord): String
  + supports(type: FileType): boolean
}

class PdfTextExtractor {
  - pdfLibrary: String
  + extractText(record: PatientRecord): String
  + supports(type: FileType): boolean
}

class ImageOcrExtractor {
  - ocrLanguage: String
  - minDpi: int
  + extractText(record: PatientRecord): String
  + supports(type: FileType): boolean
}

interface INERModel {
  + recognize(text: String): List<MedicalEntity>
  + getModelVersion(): String
}

class ClinicalNERModel {
  - modelPath: String
  - modelVersion: String
  - device: String
  + recognize(text: String): List<MedicalEntity>
  + getModelVersion(): String
}

RecordParser .right.> PatientRecord : uses
RecordParser -down-> MedicalEntities : creates
MedicalEntities "1" *-down- "0..*" MedicalEntity : contains
RecordParser "1" o-left- "1..*" ITextExtractor : textExtractors
RecordParser "1" --> "1" INERModel : nerModel
RecordParser "1" --> "1" PIIRedactor : redactor
PdfTextExtractor .up.|> ITextExtractor
ImageOcrExtractor .up.|> ITextExtractor
ClinicalNERModel .up.|> INERModel
PatientRecord ..> PIIRedactor : getSanitizedText() dùng
PatientRecord --> FileType
PatientRecord --> ParseStatus
MedicalEntity --> EntityType
@enduml
```

Bổ sung so với mã gợi ý: enum `FileType`, `ParseStatus`, `EntityType`; lớp `MedicalEntity`; interface `ITextExtractor`, `INERModel` cùng các lớp hiện thực; `PIIRedactor`; thuộc tính/phương thức xử lý thực tế (ngưỡng tin cậy, chuẩn hóa văn bản, cập nhật trạng thái).

## 4. Nhiệm vụ 3 – Data Model

![Data Model](diagrams/data_model.png)

```plantuml
@startuml
title IMRS - Data Model (Patient / MedicalRecord / AILog)
hide circle
skinparam nodesep 90
skinparam ranksep 90
skinparam shadowing false
skinparam defaultFontName Arial

entity "Patient" as patient {
  * patient_id : UUID <<PK>>
  --
  * medical_record_no : VARCHAR(20) <<UNIQUE>>
  * full_name : VARCHAR(150)
  * date_of_birth : DATE
  * gender : CHAR(1)
    national_id_hash : CHAR(64)
    phone : VARCHAR(20)
  * created_at : TIMESTAMP
}

entity "MedicalRecord" as record {
  * record_id : UUID <<PK>>
  --
  * patient_id : UUID <<FK>>
  * uploaded_by : UUID
  * file_type : VARCHAR(10)
  * storage_path : TEXT
    raw_text : TEXT
    sanitized_text : TEXT
    entities_json : JSONB
  * status : VARCHAR(20)
  * uploaded_at : TIMESTAMP
}

entity "AILog" as ailog {
  * log_id : BIGSERIAL <<PK>>
  --
  * user_id : UUID
    patient_id : UUID <<FK>>
    record_id : UUID <<FK>>
  * query_text_redacted : TEXT
  * response_summary : TEXT
  * model_name : VARCHAR(50)
  * model_version : VARCHAR(20)
  * ttft_ms : INTEGER
  * total_latency_ms : INTEGER
  * is_fallback : BOOLEAN
  * security_flag : VARCHAR(30)
  * created_at : TIMESTAMP
}

patient "1" ||--o{ "0..*" record : sở hữu
patient "0..1" |o--o{ "0..*" ailog : được tra cứu trong
record "0..1" |o--o{ "0..*" ailog : được tham chiếu bởi
@enduml
```

| Quan hệ | Bội số | Khóa ngoại |
|---|---|---|
| Patient – MedicalRecord | 1 – 0..* | `MedicalRecord.patient_id → Patient.patient_id` (NOT NULL) |
| Patient – AILog | 0..1 – 0..* | `AILog.patient_id → Patient.patient_id` (nullable: câu hỏi phác đồ chung không gắn bệnh nhân) |
| MedicalRecord – AILog | 0..1 – 0..* | `AILog.record_id → MedicalRecord.record_id` (nullable) |

## 5. Component & Connector View (Runtime)

Góc nhìn runtime: các thành phần chạy độc lập và connector giữa chúng (giao thức, đồng bộ/bất đồng bộ). Tên thành phần giữ nhất quán với Layered View.

![C&C View](diagrams/cc_view.png)

```plantuml
@startuml
title IMRS - Component & Connector View (Runtime)
skinparam shadowing false
skinparam defaultFontName Arial
skinparam componentStyle uml2
skinparam nodesep 60
skinparam ranksep 70
skinparam rectangle {
  BackgroundColor<<tier>> #F7F7F7
  BorderStyle<<tier>> dashed
}
skinparam component {
  BackgroundColor<<external>> #EEEEEE
}

actor "Bác sĩ" as doctor

rectangle "Client tier" <<tier>> {
  component "Web Client (SPA)" as client
}

rectangle "Application tier (cụm máy chủ nội bộ)" <<tier>> {
  component "WebUIController\n(REST API)" as api
  component "SpeechInterface\n(ASR)" as asr
  component "QueryOrchestrator\n[circuit breaker]" as orch
  component "RecordParser\n(worker)" as parser
  component "PIIRedactor" as redact
  queue "Job Queue\n(parse-jobs)" as mq
}

rectangle "AI serving tier (1× GPU RTX 4090 dùng chung)" <<tier>> {
  component "LLM Inference Server\n(primary, GPU)" as llm
  component "Embedding Service\n(GPU)" as emb
  component "Clinical NER Model\n(GPU)" as ner
  component "Fallback LLM\n(CPU, ngoại tuyến)" as fallback
}

rectangle "Data tier" <<tier>> {
  database "PostgreSQL" as pg
  database "Qdrant" as qd
  storage "File Storage\n(tệp bệnh án gốc)" as fs
}

component "Identity Provider\n(LDAP/OIDC)" as idp <<external>>
component "Kênh cảnh báo nội bộ" as alert <<external>>

' Quy ước: <--> = request/reply (gửi yêu cầu, nhận dữ liệu trả về)
'          -->  = chỉ đẩy dữ liệu đi (ghi, publish/consume, cảnh báo)

' --- Client <-> Application (request/reply, streaming)
doctor <--> client : thao tác /\nxem kết quả
client <--> api : HTTPS/REST /\nSSE stream câu trả lời
client <--> asr : WebSocket full-duplex\n(audio / transcript)
api <--> idp : OIDC\n(token / claims)

' --- UC-01/UC-02: tải lên rồi xử lý bất đồng bộ
api --> fs : ghi tệp
api --> mq : publish job\n(async)
mq --> parser : consume\n(async)
parser <--> fs : đọc tệp
parser <--> redact : text / text đã che PII\n[in-process]
parser <--> ner : text / thực thể\n[HTTP/gRPC]
parser <--> emb : chunks / vectors

' --- UC-03: hỏi đáp RAG
api <--> orch : askQuestion() /\nstream câu trả lời
asr <--> orch : transcript /\ncâu trả lời
orch <--> redact : context / context đã che PII\n[in-process]
orch <--> emb : query / vector
orch <--> llm : prompt / token stream\n[HTTP]
orch <..> fallback : failover khi\ncircuit mở (QA-03)
orch --> alert : sự kiện bảo mật\n(QA-02)

' --- Truy cập dữ liệu
api <--> pg : SQL đọc/ghi
parser <--> pg : SQL đọc/ghi
orch <--> pg : SQL (đọc bệnh án, ghi AILog)
parser --> qd : gRPC upsert
orch <--> qd : gRPC query / top-k

legend right
  |= Ký hiệu |= Ý nghĩa |
  | Component | Thành phần chạy độc lập lúc runtime |
  | Hàng đợi | Connector bất đồng bộ (publish/consume) |
  | Hình trụ / storage | Kho dữ liệu |
  | Mũi tên hai chiều | Request/reply: gửi yêu cầu và nhận dữ liệu trả về (nhãn: đi / về) |
  | Mũi tên một chiều | Chỉ đẩy dữ liệu đi: ghi, publish/consume, cảnh báo |
  | Nét đứt | Connector dự phòng, chỉ dùng khi LLM chính lỗi |
  | [in-process] | Gọi hàm trong cùng tiến trình |
  | Khung nét đứt | Nhóm thành phần theo tầng triển khai |
endlegend
@enduml
```

| Connector | Chiều | Kiểu | Thành phần | Phục vụ |
|---|---|---|---|---|
| HTTPS/REST + SSE stream | ⇄ | Request/reply + streaming | Web Client → WebUIController | UC-01, UC-03; stream token đầu tiên sớm (QA-01) |
| WebSocket (audio / transcript) | ⇄ | Streaming full-duplex | Web Client → SpeechInterface | Hỏi bằng giọng nói |
| Job Queue `parse-jobs` | → | Publish/consume bất đồng bộ | WebUIController → RecordParser | Tải lên trả về ngay; NER/OCR chạy nền (UC-01 → UC-02) |
| HTTP stream (generate) | ⇄ | Request/streaming | QueryOrchestrator → LLM Inference Server | UC-03 |
| Failover (nét đứt) | ⇄ | Dự phòng qua circuit breaker | QueryOrchestrator → Fallback LLM (CPU) | QA-03: chuyển trong ≤ 5 giây |
| in-process | ⇄ | Gọi hàm | RecordParser / QueryOrchestrator → PIIRedactor | Che PII trước khi lưu và trước khi gửi LLM (BC-04) |
| SQL / gRPC | ⇄ (upsert →) | Request/reply | Dịch vụ → PostgreSQL / Qdrant | Qua RelationalDBConnector, VectorDBConnector |
| Sự kiện bảo mật | → | Fire-and-forget | QueryOrchestrator → Kênh cảnh báo | QA-02: cảnh báo ≤ 60 giây |

**Quy ước chiều mũi tên:** `<-->` (⇄) là request/reply, bên gọi gửi yêu cầu và nhận dữ liệu trả về để dùng (SQL đọc/ghi, query top-k, gọi LLM, đọc tệp, xác thực). `-->` (→) là chỉ đẩy dữ liệu đi, không chờ dữ liệu về (ghi tệp, publish/consume hàng đợi, upsert vector, cảnh báo).

LLM, Embedding và NER cùng nằm trên một GPU RTX 4090 (TC-02). Đây là rủi ro tranh chấp tài nguyên đã ghi ở QA-01; RecordParser chạy bất đồng bộ qua hàng đợi nên tải NER không chặn luồng hỏi đáp.

## 6. Database Schema (PostgreSQL + Qdrant)

Lược đồ vật lý mở rộng từ Data Model (mục 4): giữ nguyên `patient`, `medical_record`, `ai_log` và bổ sung các bảng phục vụ phân quyền, RAG và nhật ký bảo mật.

![Database Schema](diagrams/database.png)

```plantuml
@startuml
title IMRS - Database Schema (PostgreSQL + Qdrant)
hide circle
hide empty methods
skinparam shadowing false
skinparam defaultFontName Arial
skinparam linetype ortho
skinparam nodesep 70
skinparam ranksep 70
skinparam package {
  BackgroundColor #FAFAFA
}

package "PostgreSQL – imrs_db" {
  entity "department" as department {
    * department_id : UUID <<PK>>
    --
    * code : VARCHAR(20) <<UNIQUE>>
    * name : VARCHAR(150)
  }

  entity "app_user" as app_user {
    * user_id : UUID <<PK>>
    --
    * idp_subject : VARCHAR(100) <<UNIQUE>>
    * department_id : UUID <<FK>>
    * full_name : VARCHAR(150)
    * role : VARCHAR(20)
    * is_locked : BOOLEAN
    * created_at : TIMESTAMP
  }

  entity "patient" as patient {
    * patient_id : UUID <<PK>>
    --
    * medical_record_no : VARCHAR(20) <<UNIQUE>>
    * full_name : VARCHAR(150)
    * date_of_birth : DATE
    * gender : CHAR(1)
      national_id_hash : CHAR(64)
      phone : VARCHAR(20)
    * created_at : TIMESTAMP
  }

  entity "medical_record" as medical_record {
    * record_id : UUID <<PK>>
    --
    * patient_id : UUID <<FK>>
    * department_id : UUID <<FK>>
    * uploaded_by : UUID <<FK>>
    * file_type : VARCHAR(10)
    * storage_path : TEXT
      raw_text : TEXT
      sanitized_text : TEXT
      entities_json : JSONB
    * status : VARCHAR(20)
    * uploaded_at : TIMESTAMP
  }

  entity "guideline_document" as guideline_document {
    * doc_id : UUID <<PK>>
    --
    * title : VARCHAR(255)
    * version : VARCHAR(20)
    * effective_date : DATE
    * storage_path : TEXT
      indexed_at : TIMESTAMP
  }

  entity "document_chunk" as document_chunk {
    * chunk_id : UUID <<PK>>
    --
    * doc_id : UUID <<FK>>
    * chunk_index : INTEGER
    * content : TEXT
    * qdrant_point_id : UUID <<UNIQUE>>
  }

  entity "ai_log" as ai_log {
    * log_id : BIGSERIAL <<PK>>
    --
    * user_id : UUID <<FK>>
      patient_id : UUID <<FK>>
      record_id : UUID <<FK>>
    * query_text_redacted : TEXT
    * response_summary : TEXT
    * model_name : VARCHAR(50)
    * model_version : VARCHAR(20)
    * ttft_ms : INTEGER
    * total_latency_ms : INTEGER
    * is_fallback : BOOLEAN
    * security_flag : VARCHAR(30)
    * created_at : TIMESTAMP
  }

  entity "ai_log_citation" as ai_log_citation {
    * log_id : BIGINT <<PK, FK>>
    * chunk_id : UUID <<PK, FK>>
    --
    * rank : SMALLINT
    * score : REAL
  }

  entity "security_event" as security_event {
    * event_id : BIGSERIAL <<PK>>
    --
      user_id : UUID <<FK>>
    * source_ip : INET
    * event_type : VARCHAR(30)
    * payload_hash : CHAR(64)
    * severity : VARCHAR(10)
    * created_at : TIMESTAMP
  }
}

package "Qdrant (vector DB)" {
  entity "guideline_chunks" as q_guideline <<collection>> {
    * id : UUID = document_chunk.qdrant_point_id
    --
    * vector : FLOAT[1024] (cosine)
    * payload.doc_id : UUID
    * payload.version : VARCHAR
  }

  entity "record_chunks" as q_record <<collection>> {
    * id : UUID
    --
    * vector : FLOAT[1024] (cosine)
    * payload.record_id : UUID
    * payload.patient_id : UUID
    * payload.department_id : UUID
  }
}

department ||--o{ app_user : có
department ||--o{ medical_record : điều trị tại
app_user ||--o{ medical_record : tải lên
patient ||--o{ medical_record : sở hữu
guideline_document ||--o{ document_chunk : chia thành
app_user ||--o{ ai_log : hỏi
patient |o--o{ ai_log : được tra cứu trong
medical_record |o--o{ ai_log : được tham chiếu bởi
ai_log ||--o{ ai_log_citation : trích dẫn
document_chunk ||--o{ ai_log_citation : được trích dẫn
app_user |o--o{ security_event : gây ra

document_chunk ||..|| q_guideline : qdrant_point_id
medical_record ||..o{ q_record : record_id

legend right
  |= Ký hiệu |= Ý nghĩa |
  | * cột | NOT NULL |
  | <<PK>> / <<FK>> / <<UNIQUE>> | Khóa chính / khóa ngoại / duy nhất |
  | Vạch kép → chân chim có vòng | 1 – 0..* (khóa ngoại NOT NULL) |
  | Vòng + vạch → chân chim có vòng | 0..1 – 0..* (khóa ngoại cho phép NULL) |
  | Nét đứt | Liên kết logic sang Qdrant (không có FK vật lý) |
  | <<collection>> | Collection vector trong Qdrant |
endlegend
@enduml
```

| Bảng / collection | Vai trò | Driver |
|---|---|---|
| `department`, `app_user` | Người dùng ánh xạ từ IdP, phân quyền theo khoa; `is_locked` để khóa tài khoản | E-01, QA-02 |
| `patient`, `medical_record` | Như Data Model; thêm `department_id`, `uploaded_by` để kiểm tra quyền truy cập bệnh án | UC-01, UC-02, BC-04 |
| `guideline_document`, `document_chunk` | Tài liệu phác đồ và các đoạn đã cắt để lập chỉ mục | UC-03 |
| `ai_log`, `ai_log_citation` | Nhật ký truy vấn AI và các đoạn tài liệu được trích dẫn | QA-01, QA-03, BC-03 (audit) |
| `security_event` | Nhật ký bảo mật: IP, loại tấn công, mã băm payload | QA-02 |
| Qdrant `guideline_chunks` | Vector của `document_chunk` (id = `qdrant_point_id`) | UC-03, QA-01 |
| Qdrant `record_chunks` | Vector bệnh án; payload `department_id`, `patient_id` để lọc theo quyền khi tìm top-k | QA-02 |

## 7. Legend – Chú giải các loại đường nối

| Loại | PlantUML | Ý nghĩa |
|---|---|---|
| Association | `A --> B` | A giữ tham chiếu lâu dài tới B (thuộc tính); ghi bội số hai đầu, vd `"1" --> "0..*"`. |
| Dependency | `A ..> B` | A dùng B tạm thời (tham số, biến cục bộ, kiểu trả về) – "uses". |
| Realization | `A ..\|> B` | Lớp A hiện thực interface B. |
| Composition | `A *-- B` | B là bộ phận của A, bị hủy cùng A. |
| Aggregation | `A o-- B` | B là bộ phận của A nhưng tồn tại độc lập. |
| Allowed-to-use (Layered) | `A -down-> B` | Module lớp trên được dùng module lớp dưới; luôn **một chiều** (hai chiều = vòng phụ thuộc giữa các lớp). |
| Quan hệ ER | `\|\|--o{`, `\|o--o{` | Crow's foot: 1 – 0..\* và 0..1 – 0..\*. |
| Request/reply (SCD, C&C) | `a <--> b : đi / về` | Hai chiều: gửi yêu cầu và nhận dữ liệu trả về. |
| Một chiều (SCD, C&C) | `a --> b : nhãn` | Chỉ đẩy dữ liệu đi (ghi, publish, cảnh báo). |
| Luồng bị cấm (SCD) | `a -[#C62828,dashed]-> b` | Nét đứt đỏ: không có luồng dữ liệu (TC-03, BC-04). |
| Hàng đợi (C&C) | `queue "..."` | Connector bất đồng bộ publish/consume. |
| Dự phòng (C&C) | `a <..> b` | Connector chỉ dùng khi thành phần chính lỗi. |
| Liên kết logic (DB) | `a \|\|..o{ b` | Tham chiếu sang Qdrant, không có khóa ngoại vật lý. |

## 8. Thuyết minh – Cấu trúc tĩnh hỗ trợ Modifiability

**Phân lớp nghiêm ngặt.** Mỗi lớp chỉ dùng lớp ngay bên dưới, không có mũi tên đi ngược lên hay nhảy cóc, nên không có vòng lặp phụ thuộc và mỗi thay đổi được khoanh vùng trong một lớp. Thay Qdrant bằng pgvector chỉ ảnh hưởng `VectorDBConnector`; thêm kênh giao diện mới (app di động, trợ lý giọng nói) chỉ thêm module ở Presentation mà không sửa `RecordParser` hay `QueryOrchestrator`. Lớp Persistence là trung gian (*Use an Intermediary / Encapsulate*) che giấu SQL và API vector DB khỏi nghiệp vụ; mỗi lớp có thể kiểm thử độc lập bằng cách mock lớp dưới.

**Phụ thuộc vào trừu tượng.** `RecordParser` chỉ phụ thuộc `ITextExtractor` và `INERModel` (Dependency Inversion, *Abstract Common Services*). Hỗ trợ định dạng mới (vd DICOM) chỉ cần thêm một lớp hiện thực `ITextExtractor`; thay mô hình NER (TC-04 yêu cầu mô hình mã nguồn mở có thể thay thế) chỉ cần lớp mới hiện thực `INERModel` – `RecordParser` không phải sửa (Open/Closed). `PIIRedactor` là module riêng dùng chung cho `RecordParser` và `QueryOrchestrator`, nên quy tắc che PII (BC-04) chỉ sửa một chỗ. Ở mức dữ liệu, `entities_json` dạng JSONB cho phép thêm loại thực thể mới mà không cần migrate lược đồ; `AILog` tách khỏi dữ liệu lâm sàng nên đổi chính sách lưu nhật ký không ảnh hưởng bệnh án, và các cột `ttft_ms`, `is_fallback`, `security_flag` cung cấp số liệu đo cho QA-01, QA-03, QA-02.
