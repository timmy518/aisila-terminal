"""Claude 번역 모듈 연결."""

try:
    import claude_tr  # 뉴스 제목 번역 — Claude 엔진 (10-27 사용자 "2번방식": 시장 탭·어려운 문자는 Sonnet, 나머지 Haiku · 임시방편, claude_tr.py)
except Exception as e:
    claude_tr = None
    print(f"[market] claude_tr 불러오기 실패: {e}")
