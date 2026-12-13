    // ---------------------------------------------------------------- 토스증권 Open API 열쇠 칸 (2026-10-27 사용자 "키는 니가 api넣는칸을 따로 만들어줘 그럼 넣을게")
    // 서버(toss.py → data/settings.json)에 저장한다. 넣은 값은 다시 보여 주지 않는다. 시세 줄에 붙이는 것은 사용자 승인 뒤
    const TOSS_KEYS = [['toss_client_id', 'client_id', 'tsck_live_…'], ['toss_client_secret', 'client_secret', 'WTS 화면의 복사 단추로 붙여 넣기']];
    let tossState = null, tossMsg = '';  // tossState: null 읽는 중 · false 서버에 아직 없음(다시 켜기 전) · 상태
