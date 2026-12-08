"""PoC Lab 4: so sánh Pre-filter và Post-filter khi tìm top-k có phân quyền theo khoa.

- Embedder dựa trên luật (rule-based), 5 chiều, chuẩn hóa L2: đủ để thấy cách cosine similarity hoạt động
  mà không cần tải mô hình (chạy được trên laptop, không cần mạng – đúng tinh thần TC-03).
- Pre-filter: lọc theo quyền TRƯỚC khi xếp hạng (giống Qdrant filter trong truy vấn).
- Post-filter: lấy top-k toàn kho rồi mới bỏ tài liệu không có quyền -> có thể trả < k (UNDERRUN).
Chạy: python LAB4/scripts/simulate_rag_verifier.py
"""
import math

# 5 chiều ngữ nghĩa: tim mạch, nội tiết/đái tháo đường, kháng sinh/nhiễm khuẩn, nhi khoa, hô hấp
AXES = {
    0: ("tim", "huyết áp", "suy tim", "mạch vành", "statin"),
    1: ("đái tháo đường", "insulin", "đường huyết", "hba1c", "metformin"),
    2: ("kháng sinh", "nhiễm khuẩn", "sốt", "amoxicillin", "cấy máu"),
    3: ("trẻ", "nhi", "sơ sinh", "liều theo cân nặng", "tiêm chủng"),
    4: ("hen", "phổi", "khó thở", "copd", "khí dung"),
}


def l2(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n else v


def embed(text):
    t = text.lower()
    return l2([float(sum(t.count(k) for k in kws)) for kws in AXES.values()])


def cosine(a, b):
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


# Kho phác đồ: (id, khoa được phép, nội dung). COMMON = mọi bác sĩ đều xem được.
DOCS = [
    ("D01", "CARDIO", "Phác đồ suy tim mạn: chẹn beta, ức chế men chuyển, theo dõi huyết áp."),
    ("D02", "CARDIO", "Hội chứng mạch vành cấp: statin liều cao, kháng kết tập tiểu cầu, tim mạch can thiệp."),
    ("D03", "ENDO", "Đái tháo đường type 2: metformin, mục tiêu HbA1c dưới 7%, theo dõi đường huyết."),
    ("D04", "ENDO", "Insulin nền và insulin nhanh, xử trí hạ đường huyết, đái tháo đường kèm suy tim."),
    ("D05", "PEDS", "Sốt ở trẻ sơ sinh: cấy máu, kháng sinh theo kinh nghiệm, liều theo cân nặng."),
    ("D06", "PEDS", "Hen phế quản ở trẻ: khí dung, đánh giá khó thở, liều theo cân nặng cho nhi."),
    ("D07", "COMMON", "Nguyên tắc dùng kháng sinh hợp lý: amoxicillin, nhiễm khuẩn hô hấp, cấy trước khi dùng."),
    ("D08", "COMMON", "Tăng huyết áp ở người lớn: mục tiêu huyết áp, thay đổi lối sống, tim mạch dự phòng."),
    ("D09", "PULMO", "COPD đợt cấp: khí dung giãn phế quản, đánh giá khó thở, phổi tắc nghẽn."),
    ("D10", "PULMO", "Viêm phổi cộng đồng: kháng sinh, cấy máu, nhiễm khuẩn phổi, sốt kéo dài."),
]
INDEX = [(d, dept, txt, embed(txt)) for d, dept, txt in DOCS]


def allowed(user_dept, doc_dept):
    return doc_dept in (user_dept, "COMMON")


def pre_filter(q, user_dept, k):
    qv = embed(q)
    cands = [(cosine(qv, v), d) for d, dept, _, v in INDEX if allowed(user_dept, dept)]
    return sorted(cands, reverse=True)[:k]


def post_filter(q, user_dept, k):
    qv = embed(q)
    top = sorted(((cosine(qv, v), d, dept) for d, dept, _, v in INDEX), reverse=True)[:k]
    return [(s, d) for s, d, dept in top if allowed(user_dept, dept)]


QUESTIONS = [
    ("CARDIO", "Bệnh nhân suy tim có đái tháo đường thì dùng insulin và statin thế nào?"),
    ("PEDS", "Trẻ sơ sinh sốt cao, chọn kháng sinh và liều theo cân nặng ra sao?"),
    ("CARDIO", "Xử trí COPD đợt cấp khó thở, khí dung thế nào?"),
]


MIN_SCORE = 0.55  # ngưỡng "đủ căn cứ" dùng trong rag_sequence.puml


def main(k=3):
    results = []
    for dept, q in QUESTIONS:
        pre, post = pre_filter(q, dept, k), post_filter(q, dept, k)
        status = "UNDERRUN" if len(post) < k else "OK"
        print(f"\n[{dept}] {q}")
        print("  Pre-filter :", ", ".join(f"{d}({s:.3f})" for s, d in pre))
        if max(s for s, _ in pre) < MIN_SCORE:
            print(f"  -> mọi điểm < {MIN_SCORE}: trả lời 'không đủ căn cứ', không gọi LLM")
        print("  Post-filter:", ", ".join(f"{d}({s:.3f})" for s, d in post) or "(rỗng)", f"-> {len(post)}/{k} {status}")
        results.append((dept, len(pre), len(post)))
    # Cosine chỉ phụ thuộc HƯỚNG: nhân vector với hằng số dương không đổi điểm
    a, b = embed(QUESTIONS[0][1]), embed(DOCS[0][2])
    scaled = [x * 7.5 for x in a]
    print(f"\ncos(q, D01) = {cosine(a, b):.6f}; cos(7.5*q, D01) = {cosine(scaled, b):.6f}")
    return results, cosine(a, b), cosine(scaled, b)


if __name__ == "__main__":
    res, c1, c2 = main()
    # self-check: pre-filter luôn đủ k khi kho được phép có >= k tài liệu; post-filter thì không
    assert all(n_pre == 3 for _, n_pre, _ in res)
    assert any(n_post < 3 for _, _, n_post in res), "kỳ vọng ít nhất một ca UNDERRUN"
    assert abs(c1 - c2) < 1e-12
    # pre-filter không bao giờ trả tài liệu ngoài quyền
    for dept, q in QUESTIONS:
        assert all(allowed(dept, dict((d, dp) for d, dp, _ in DOCS)[doc]) for _, doc in pre_filter(q, dept, 3))
    print("\nself-check OK")
