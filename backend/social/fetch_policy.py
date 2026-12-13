"""소셜 수집 보관 기간과 휴지 시간."""
import re

SOCIAL_MAX_AGE = 48 * 3600  # 글이 뜸한 분석가 계정도 보이게 이틀치
RE_ONLY_LINKS = re.compile(r"(?:https?://\S+\s*)+")
# 블루스카이는 웹 RSS 대신 공식 공개 API 로 받는다 (10-28 사용자 승인). 웹 RSS 는 bsky.app/profile/<이름>/rss → 302 → /profile/did:…/rss 로 계정 하나에 두 번 부르고,
# 재시작 때 1초 간격(실제 초당 2번)으로도 약 4분·500번 뒤 429 로 막혔다(오류 계정 215). 공개 API 는 다른 서버이고 계정 하나에 한 번이다.
# 웹 RSS 와 같게: 답글 빼고(filter=posts_no_replies) 최근 30개, 다시 올린 글(reason)은 뺀다. 글 주소는 RSS 때와 같은 꼴(지금 이름 + 글 번호)이라 id·번역 기억이 그대로 맞는다.
BSKY_API = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
# 계정 주인이 '로그인한 사람에게만 보이기'로 해 둔 계정(작성자 라벨 !no-unauthenticated — 웹 RSS 는 403 을 주던 31곳)은 그 뜻대로 글을 쓰지 않고 하루 뒤 다시 본다(설정을 바꿨을 수 있어 목록에서 빼지는 않는다)
SOCIAL_NOAUTH_REST = 86400
SOCIAL_BSKY_GONE_REST = 6 * 3600  # 공개 API 가 400(계정을 못 찾음)을 주면 쉬는 시간
