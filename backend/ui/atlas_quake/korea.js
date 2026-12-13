    // ---------------------------------------------------------------- 대한민국 탭: 한국 기상청 지진해일 특보·정보(공식 발표 — 맨 앞) + 일본 동해·대한해협 쪽 쓰나미 경보/주의보 (30초마다)
    // 1983·1993년 동해 지진해일은 일본 쪽에서 일어나 1시간 20분~1시간 40분 뒤 울릉도·동해안에 닿았다 → 일본 기상청 발표를 한국 탭에서도 먼저 본다
    function krAttach() { style(); if (!krTimer) krTick(); }
    function krDetach() { clearTimeout(krTimer); krTimer = 0; krSeen = null; kmaSeen = null; hideToast(); }
    async function krTick() {
        krTimer = 0; if (mode !== 'kr') return;
        if (!document.hidden && mapShown()) {
            const get = (u) => fetch(u, { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
            const [jp, kr] = await Promise.all([get(API + 'tsunami'), get(KAPI + 'tsunami')]);  // 한국 기상청 쪽은 서버를 다시 켜기 전이면 404 → null (일본 쪽만 보인다)
            if (jp) tsunami = jp;
            if (kr && typeof kr === 'object' && 'current' in kr && !kr.loading) kmaTsu = kr;  // 서버가 막 켜져 아직 받는 중(loading)인 응답은 바탕으로 쓰지 않는다
            else if (kmaTsu && Date.now() / 1000 - (kmaTsu.now || 0) > 600) kmaTsu = null;  // 10분 넘게 못 받으면 받아 둔 발표를 띄우지 않는다
            if (mode === 'kr') { try { krZoom(); renderToast(); } catch (e) { /* 다음 차례에 */ } }
        }
        if (mode === 'kr') krTimer = setTimeout(krTick, 30000);
    }
