# Sandbox cho DataAnalysisAgent: chỉ chạy đoạn mã Python thống kê do LLM sinh ra.
# Image build trong mạng nội bộ từ registry nội bộ (TC-03); không cài trình biên dịch, không có shell tiện ích thừa.
FROM python:3.12-slim

# Chỉ các thư viện phân tích được duyệt trước, ghim phiên bản
RUN pip install --no-cache-dir pandas==2.2.3 numpy==2.1.3 \
 && rm -rf /root/.cache /usr/share/doc /usr/share/man

# Chạy bằng user không đặc quyền có sẵn trong image (nobody, uid 65534)
WORKDIR /work
USER 65534:65534

# Mã cần chạy được mount chỉ-đọc vào /work/job.py; dữ liệu vào là tệp CSV đã che PII ở /work/input
ENTRYPOINT ["python", "-I", "-B", "/work/job.py"]
