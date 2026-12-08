#!/usr/bin/env bash
# Chạy một đoạn mã do DataAnalysisAgent sinh ra trong container cô lập (ADR-0004).
# Dùng: ./run_sandbox.sh <job.py> <input.csv>   -> kết quả JSON in ra stdout
set -euo pipefail

JOB="$(realpath "$1")"
INPUT="$(realpath "$2")"
IMAGE="registry.benhvien.local/imrs/analysis-sandbox:1.0"

# timeout ngoài cùng: giết container nếu chạy quá 30 s, kể cả khi docker treo
exec timeout --kill-after=5s 30s docker run --rm \
  --network none \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --user 65534:65534 \
  --memory 256m --memory-swap 256m \
  --cpus 0.5 \
  --pids-limit 64 \
  --ulimit nofile=64:64 \
  -v "$JOB":/work/job.py:ro \
  -v "$INPUT":/work/input/data.csv:ro \
  "$IMAGE"

# Ý nghĩa từng tham số và mối đe dọa nó chặn: xem LAB6/LAB6_EVALUATION_REPORT.md, mục 4.2.
