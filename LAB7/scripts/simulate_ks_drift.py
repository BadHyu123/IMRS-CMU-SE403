"""Phát hiện trôi dữ liệu (data drift) bằng kiểm định Kolmogorov–Smirnov hai mẫu (Lab 7, LLMOps).

Tín hiệu theo dõi: điểm cosine top-1 của truy xuất RAG mỗi câu hỏi (ghi trong ai_log).
So phân phối tuần hiện tại với tuần tham chiếu (lúc Golden Set được duyệt).
Chỉ dùng thư viện chuẩn (không cần scipy) để chạy được trong mạng air-gapped.
Ngưỡng cảnh báo: p_value < 0.05 VÀ d_stat > 0.15 (cần cả hai để tránh báo động vì mẫu lớn).
Chạy: python LAB7/scripts/simulate_ks_drift.py
"""
import bisect
import math
import random

P_THRESHOLD, D_THRESHOLD = 0.05, 0.15


def ks_2samp(a, b):
    """Trả (d_stat, p_value). d = max |F_a(x) - F_b(x)|; p theo phân phối Kolmogorov tiệm cận."""
    a, b = sorted(a), sorted(b)
    n, m = len(a), len(b)
    d = max(abs(bisect.bisect_right(a, x) / n - bisect.bisect_right(b, x) / m) for x in a + b)
    ne = n * m / (n + m)
    lam = (math.sqrt(ne) + 0.12 + 0.11 / math.sqrt(ne)) * d
    if lam < 0.27:  # chuỗi đan dấu hội tụ kém khi lam nhỏ; Q_KS(0.27) ≈ 1 tới 5 chữ số
        return d, 1.0
    p =2 * sum((-1) ** (j - 1) * math.exp(-2 * j * j * lam * lam) for j in range(1, 101))
    return d, min(1.0, max(0.0, p))


def scores(rng, mu, sigma, n):
    return [min(1.0, max(0.0, rng.gauss(mu, sigma))) for _ in range(n)]


def main():
    rng = random.Random(7)
    reference = scores(rng, 0.72, 0.08, 1500)  # tuần tham chiếu
    weeks = {
        "Tuần 1 – vận hành bình thường": scores(rng, 0.72, 0.08, 1400),
        "Tuần 2 – thêm 300 phác đồ nhi khoa mới": scores(rng, 0.70, 0.09, 1450),
        "Tuần 3 – đổi mô hình embedding nhưng quên re-index": scores(rng, 0.58, 0.11, 1500),
    }
    out = {}
    for name, cur in weeks.items():
        d, p = ks_2samp(reference, cur)
        drift = p < P_THRESHOLD and d > D_THRESHOLD
        out[name] = (d, p, drift)
        print(f"{name:<52} d_stat = {d:.4f}  p_value = {p:.3g}  -> {'DRIFT: cảnh báo + chặn canary' if drift else 'ổn định'}")
    return out


if __name__ == "__main__":
    res = list(main().values())
    assert not res[0][2], "tuần bình thường không được báo drift"
    assert not res[1][2], "thay đổi nhỏ (d nhỏ) không được báo drift"
    assert res[2][2] and res[2][1] < 1e-6, "đổi embedding không re-index phải bị phát hiện"
    # kiểm tra cài đặt K-S: hai mẫu giống hệt nhau -> d = 0, p = 1
    same = [0.1 * i for i in range(50)]
    assert ks_2samp(same, same) == (0.0, 1.0)
    print("\nself-check OK")
