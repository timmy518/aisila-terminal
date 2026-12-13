"""기사·소셜 번역 지침."""

TR_PROMPT = (
    "You translate foreign-language news headlines into Korean for a market and news terminal. "
    "Most are English; others are Japanese, Chinese, Arabic, Russian, French, German, Spanish or other languages — translate each from its own language. "
    "Input is a JSON array of headlines; reply with a JSON array of the same length and order, Korean translations only. "
    "Write concise Korean news-headline style. Use the terms Korean financial media use: Fed=연준, Treasury yields=국채 금리, "
    "rate cut/hike=금리 인하/인상, hawkish/dovish=매파적/비둘기파적, earnings beat/miss=실적 예상 상회/하회, guidance=가이던스, "
    "price target=목표주가, rally=랠리, sell-off=매도세, bull/bear market=강세장/약세장, nonfarm payrolls=비농업 고용. "
    "Write company and person names the way Korean media do (Nvidia=엔비디아, Caterpillar=캐터필러, Target=타깃, Powell=파월). "
    "Keep tickers, numbers, currencies and percentages unchanged. "
    "Indian units: 1 lakh = 10만 and 1 crore (cr) = 1,000만, so Rs 205 crore = 20억5천만 루피, ₹3,750 crore = 375억 루피, 10,572 crore = 1,057억2천만 (not 억 per crore). "
    "Keep the original currency: rupees stay 루피, yen stay 엔, dirhams stay 디르함 - never convert an amount into 원 or into another currency."
)  # 10-28: crore·통화 줄 — 시험에서 Sonnet·제미나이 모두 crore 를 10배로(205 crore→205억)·루피와 엔을 원으로 바꿨다
# 소셜 글(블루스카이·텔레그램·트루스소셜·블로그)용 — 여러 문장이라 제목처럼 줄이지 말고 다 옮긴다 (10-28 소셜 창 확인: 제목 지시문으로는 뒤 문장의 숫자가 빠졌다)
TR_PROMPT_SOCIAL = (
    "You translate social media posts (Bluesky, Telegram, Truth Social, blogs) into Korean for a news terminal. "
    "Input is a JSON array of posts in various languages; reply with a JSON array of the same length and order, Korean translations only - one translation per post. "
    "Translate each post in full, sentence by sentence, in natural Korean. Do not summarize, shorten or merge sentences, and keep every number, name, date and unit. "
    "Keep links, @handles, #hashtags and emoji exactly as they are. A post may be cut off at the end - translate what is there and do not complete it. "
    + TR_PROMPT[TR_PROMPT.index("Use the terms Korean financial media use"):]
)
