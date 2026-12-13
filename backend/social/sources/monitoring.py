"""소셜 구독 목록 중 모니터링."""
from social.platforms import BSKY

MONITOR = [
    ("Cloudflare Radar", BSKY + "radar.cloudflare.com/rss", "en", "monitor", 1800),
    ("Flightradar24", BSKY + "flightradar24.com/rss", "en", "monitor", 900),
    ("NetBlocks", BSKY + "netblocks.org/rss", "en", "monitor", 600),
    ("OPSGROUP", "https://ops.group/blog/feed/", "en", "monitor", 1800),
]
