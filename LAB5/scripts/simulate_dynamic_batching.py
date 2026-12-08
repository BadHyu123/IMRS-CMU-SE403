"""Mô phỏng Dynamic Batching của LLM Serving Gateway (Lab 5, ADR-0003).

Mô phỏng sự kiện rời rạc (discrete-event, heapq) thay cho asyncio: kết quả tất định theo seed và không
bị sai số đồng hồ ~15 ms của asyncio trên Windows khi rút ngắn thời gian.

Mô hình (GIẢ ĐỊNH, cùng tham số với capacity_estimation.xlsx):
- Đến theo Poisson, lambda = 100 bác sĩ / 30 s = 3,33 yêu cầu/s (QA-01).
- 1 GPU; thời gian xử lý một lô b (prefill + token đầu): S(b) = S1 * (1 + ALPHA * (b - 1)).
- Lô được gửi khi đủ MAX_BATCH hoặc khi yêu cầu cũ nhất đã chờ MAX_WAIT.
- TTFT = truy xuất (0,30 s) + chờ trong hàng đợi + S(b).
Chạy: python LAB5/scripts/simulate_dynamic_batching.py
"""
import heapq
import random

LAMBDA, S1, ALPHA, RETRIEVAL = 100 / 30, 0.40, 0.15, 0.30
SIM_TIME, SEED, TTFT_TARGET = 3600.0, 403, 2.0


def service_time(b):
    return S1 * (1 + ALPHA * (b - 1))


def simulate(max_batch, max_wait, lam=LAMBDA, sim_time=SIM_TIME, seed=SEED):
    rng = random.Random(seed)
    arrivals, t = [], 0.0
    while t < sim_time:
        t += rng.expovariate(lam)
        arrivals.append(t)
    queue, ttft, batches, busy = [], [], [], 0.0
    i, now = 0, 0.0
    while i < len(arrivals) or queue:
        if not queue:  # GPU rảnh, hàng đợi rỗng: nhảy tới yêu cầu kế tiếp
            now = max(now, arrivals[i])
        # nạp các yêu cầu đã đến
        while i < len(arrivals) and arrivals[i] <= now:
            queue.append(arrivals[i]); i += 1
        if len(queue) < max_batch:
            deadline = queue[0] + max_wait  # chờ thêm tới khi đủ lô hoặc hết MAX_WAIT
            need = max_batch - len(queue)
            nxt = arrivals[i + need - 1] if i + need - 1 < len(arrivals) else float("inf")
            now = max(now, min(deadline, nxt))
            while i < len(arrivals) and arrivals[i] <= now:
                queue.append(arrivals[i]); i += 1
        batch, queue = queue[:max_batch], queue[max_batch:]
        s = service_time(len(batch))
        now += s
        busy += s
        batches.append(len(batch))
        ttft.extend(RETRIEVAL + now - a for a in batch)
        if now > sim_time * 3:  # hệ quá tải (rho > 1): dừng sớm
            break
    ttft.sort()
    pct = lambda p: ttft[min(len(ttft) - 1, int(p * len(ttft)))]
    return dict(p50=pct(0.50), p95=pct(0.95), p99=pct(0.99), mean_batch=sum(batches) / len(batches),
                util=busy / now, served=len(ttft), offered=len(arrivals))


def main():
    print(f"lambda = {LAMBDA:.2f} req/s, S(b) = {S1}*(1+{ALPHA}*(b-1)) s, mô phỏng {SIM_TIME:.0f} s\n")
    print(f"{'MAX_BATCH':>9} {'MAX_WAIT':>9} {'rho(b)':>7} {'lô TB':>6} {'GPU%':>5} {'TTFT p50':>9} {'p95':>7} {'p99':>7}  QA-01")
    rows = {}
    for b in (1, 4, 8):
        for w in (0.001, 0.050, 0.500):
            r = simulate(b, w)
            rho = LAMBDA / (b / service_time(b))
            ok = r["p95"] <= TTFT_TARGET and r["served"] == r["offered"]
            rows[(b, w)] = (r, ok)
            print(f"{b:>9} {w * 1000:>7.0f}ms {rho:>7.2f} {r['mean_batch']:>6.2f} {r['util'] * 100:>4.0f}% "
                  f"{r['p50']:>8.2f}s {r['p95']:>6.2f}s {r['p99']:>6.2f}s  {'ĐẠT' if ok else 'KHÔNG ĐẠT'}")
    print("\nTải tăng gấp đôi khoảng 195 bác sĩ (lambda = 6,5 req/s), MAX_WAIT = 50 ms:")
    for b in (4, 8):
        r = simulate(b, 0.050, lam=6.5)
        ok = r["p95"] <= TTFT_TARGET
        rows[("stress", b)] = (r, ok)
        print(f"  MAX_BATCH={b}: lô TB {r['mean_batch']:.2f}, GPU {r['util'] * 100:.0f}%, "
              f"TTFT p95 {r['p95']:.2f}s  {'ĐẠT' if ok else 'KHÔNG ĐẠT'}")
    return rows


if __name__ == "__main__":
    rows = main()
    # self-check khớp phân tích ở capacity_estimation.xlsx
    assert not rows[(1, 0.050)][1], "lô 1 phải quá tải (rho = 1,33)"
    assert rows[(4, 0.050)][1] and rows[(8, 0.050)][1], "lô 4 và 8 phải đạt QA-01"
    assert rows[(8, 0.500)][0]["p50"] > rows[(8, 0.050)][0]["p50"], "MAX_WAIT lớn phải làm tăng TTFT"
    assert not rows[("stress", 4)][1] and rows[("stress", 8)][1], "lô 8 mới giữ được QA-01 khi tải gấp đôi"
    print("\nself-check OK")
