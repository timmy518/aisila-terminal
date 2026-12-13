"""Claude 번역 모델별 설정."""

HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICE = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # 100만 토큰당 달러 (입력, 출력) — Haiku 는 프롬프트 10만 토큰 이하 값
# 어려운 문자 언어 (① — 시험에서 Haiku 가 약했던 히브리어 등 + 같은 갈래의 문자들)
SONNET_LANGS = ["he", "yi", "ar", "fa", "ur", "ps", "ku", "ckb", "sd", "ug", "dv", "hi", "mr", "ne", "bn", "pa", "gu", "or", "as", "ta", "te", "kn", "ml", "si",
                "th", "lo", "km", "my", "am", "ti", "ka", "hy"]
# Haiku 를 쓰는 언어 (허용 목록) — 이 밖의 언어는 전부 Sonnet (10-27 사용자 "시험하지 않은 소량언어는 하이쿠로 시험을 해보고 지금 로직그에 맞춰서 수정해").
#   410개 시험(20개 언어) + 소량 언어 298개 시험(바탕화면 번역시험\소량언어_시험.json): Haiku 뜻 틀림이 지금 Haiku 평균(15%)보다 나쁘지 않은 소량 언어만 더함 —
#   bs 0/20 · sk 1/20 · bg 1/20 · da 1/11 · sr 3/20. Sonnet 으로: hr 5/20 · sq 5/20 · lt 5/20 · is 4/19 · lv 3/11 · no 6/20 · sl 7/20 · fi 9/20 · ms 10/20 · 10개 미만 표본 언어 · 새 언어.
#   어려운 문자 언어는 Haiku 가 148개 중 52개를 다른 제목 번역·조지아어로 냄(순서 밀림) → 늘 Sonnet. settings.json claude_haiku_langs 로 재시작 없이 바꾼다
HAIKU_LANGS = ["en", "ru", "es", "uk", "de", "tr", "pt", "fr", "ja", "ro", "zh", "hu", "nl", "pl", "it", "cs", "vi", "el", "sv", "id",
               "sr", "bs", "bg", "sk", "da"]
HAIKU_BATCH_REDO = 0.25  # 한 번 부른 Haiku 묶음에서 이만큼(그리고 3개 이상)이 검사에 걸리면 그 묶음을 통째로 Sonnet 으로 (순서가 밀렸을 수 있어서)
