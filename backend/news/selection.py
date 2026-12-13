"""시장·뉴스 목록 범위."""
from news.flash import is_flash


def visible_ids(items, now):
    # ---- 시장 탭에 나가는 목록 (연예·스포츠와 국내 일반 기사는 뺀 것)
    # 최신 400건이 기본. 해외 기사가 훨씬 많아 그것만으로는 국내·분류별 보기가 얇아지므로, 국내 기사와 분류마다 최신 것을 일정 수만큼 더 얹는다
    core = [i for i in items if not i.get("wide")]
    keep = {i["id"] for i in core[:400]}
    add = lambda rows, count: keep.update(i["id"] for i in rows[:count])
    add([i for i in core if i["lang"] == "ko"], 200)
    for cat in ("market", "crypto", "war", "politics", "general"):
        add([i for i in core if i["cat"] == cat], 100)
        add([i for i in core if i["cat"] == cat and i["lang"] == "ko"], 60)
    # 속보 테이프용: 최근 3시간 안의 속보는 건수 제한 없이 전부 남긴다. 속보가 뜸할 때를 위해 12시간 안의 것도 국내·해외 각각 최신 80건까지는 남긴다
    for home in (True, False):
        flash = [i for i in core if (i["lang"] == "ko") == home and is_flash(i)]
        keep.update(i["id"] for i in flash if i["ts"] > now - 3 * 3600)
        add([i for i in flash if i["ts"] > now - 12 * 3600], 80)
    # ---- '뉴스' 탭에 나가는 목록: 주제와 관계없이 최신 3,000건, 그리고 속보는 주제와 관계없이 같은 기준으로 더 남긴다
    # (2,000건이었는데 2026-10-10에 국내 매체 86곳과 연예·스포츠 구역을 더하면서 덮는 시간이 4시간대로 줄어 늘렸다)
    wide = {i["id"] for i in items[:3000]}
    for home in (True, False):
        flash = [i for i in items if (i["lang"] == "ko") == home and is_flash(i)]
        wide.update(i["id"] for i in flash if i["ts"] > now - 3 * 3600)
        wide.update(i["id"] for i in [i for i in flash if i["ts"] > now - 12 * 3600][:80])
    return keep, wide
