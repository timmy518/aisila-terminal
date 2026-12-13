"""번역 묶음 크기."""

TR_BATCH, TR_PER_PASS = 40, 400  # 한 번 호출에 제목 40개, 한 회차에 400개까지(10-28 120→400: 상시 번역이 뉴스 하루치·소셜 전부를 본다). 나머지는 다음 회차에
TR_BATCH_CHARS = 4000  # 한 묶음 글자 수 합 상한 (뉴스 제목 40개는 약 3천 자라 그대로 40개, 긴 소셜 글은 10~20개씩)


def _tr_chunks(titles):
    """묶음 나누기: 40개, 그리고 글자 수 합 TR_BATCH_CHARS 까지 (10-28: 소셜 글은 평균 222자·최대 400자라 40개씩이면 Haiku 순서가 밀리고 제미나이 응답이 잘렸다)"""
    out, cur, n = [], [], 0
    for t in titles:
        if cur and (len(cur) >= TR_BATCH or n + len(t) > TR_BATCH_CHARS):
            out.append(cur); cur, n = [], 0
        cur.append(t); n += len(t)
    if cur: out.append(cur)
    return out
