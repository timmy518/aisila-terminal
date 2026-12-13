    async function loadKrMap() {
        if (mapMkt === 'us' || krBusy) return;
        const want = mapMkt, started = Date.now();  // 다음 받기는 이번 요청을 보낸 때부터 잰다 (응답이 온 때부터 재면 10초가 20초로 늘었다 — 11-06)
        krBusy = true;
        try {
            const data = await getJSON('/api/mkt/kmap?idx=' + want);
            if (want !== mapMkt) return;
            krInfo = data; krAt = started; paintMapNote();
            const rows = (data.rows || []).filter((r) => r.price > 0 && r.w > 0), at = (data.ts || 0) * 1000;
            // 서버 값보다 새로 받은 실시간 값이 있으면 그것으로 — 오늘(서울) 체결만, 체결 시각끼리 비교한다(서버 t = 그 가격의 체결 시각: 토스 또는 네이버). 옛 서버(t 없음)는 받은 때로.
            // 어제 받은 체결이 밤·주말에 서버 값을 덮지 않게 (11-06 재검토 지적)
            const today = krDay(Date.now());
            const newer = (r, s) => { const k = krTickAt.get(r.sym); if (k && k.price !== r.price && krDay(k.t || k.at) === today && (s.t !== undefined ? k.t > (s.t || 0) : k.at > at)) mapApply(r, k.price, false); };
            if (rows.length && rows.length === krRows.length && rows.every((r, k) => krRows[k].sym === r.sym && krRows[k].w === r.w)) {
                rows.forEach((s, k) => {  // 칸 배치가 같으면 다시 그리지 않고 값만 고친다 — 바뀐 칸만 글자색이 물든다 (통째로 다시 그리면 무엇이 바뀌었는지 안 보였다)
                    const r = krRows[k];
                    r.price = s.price; r.d1 = s.d1; r.d5 = s.d5; r.d20 = s.d20; r.cap = s.cap; r.t = s.t;
                    r.b1 = s.b1; r.b5 = s.b5; r.b20 = s.b20;  // 오늘 기준 종가 (옛 서버는 없어서 undefined → mapApply 가 서버 값에서 다시 센다)
                    newer(r, s); queueKr(r.sym);
                });
            } else {
                rows.forEach(krAssign); rows.forEach((r) => newer(r, r));
                krRows = rows; krBySym.clear(); krRows.forEach((r) => krBySym.set(r.sym, r));
                if (onPage('map')) renderPmap();
            }
            paintKrStatus();
        } catch (err) {  // 받기 실패: 지난 정보(live·toss)는 남겨 실시간 칠하기는 이어 가고, 10초 뒤 다시 (전에는 1분 동안 멈췄다 — 검토 지적)
            if (want === mapMkt) { krInfo = Object.assign({}, krInfo || {}, { fetchErr: String((err && err.message) || err) }); krAt = started; if (!krRows.length) renderPmap(); paintKrStatus(); }
            throw err;
        }
        finally { krBusy = false; if (want !== mapMkt && mapMkt !== 'us') loadKrMap().catch((err) => console.warn(err)); }  // 받는 사이 시장을 바꿨으면 바로 새 시장으로
    }
