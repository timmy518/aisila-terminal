    // 국가교통정보센터 이달 쓴 양 (서버가 API별로 센 것 + 그쪽 인증키 화면에서 옮겨 적은 값). 대한민국 탭의 기상청 줄 밑에 보인다 — 2026-10-17
    async function itsUse() {
        if (!conf || state.region !== 'kr' || !conf.keys.its_kr_key) { itsUse.text = ''; if (el('at-its-use')) el('at-its-use').textContent = ''; return; }
        itsUse.at = Date.now();
        try {
            const u = await getJSON(API + 'its/usage'), n = (v) => Number(v || 0).toLocaleString('en-US'), list = Object.entries(u.api || {}), stop = u.stop_at || {};
            const short = { cctvInfo: 'CCTV', trafficInfo: '소통', eventInfo: '돌발', vmsInfo: 'VMS', vslInfo: 'VSL', disasterInfo: '재난', dangerousCarInfo: '위험물질', bypassFCastInfo: '예측' };
            const resting = u.resting_min || list.some(([, a]) => a.resting_min);
            itsUse.text = (list.length ? `교통정보센터 이달 ${list.map(([k, a]) => `${short[k] || a.name} ${n(a.used)}`).join(' · ')} / 각 ${n(u.limit)}건` : `교통정보센터 이달 ${n(u.calls)}건 / 각 ${n(u.limit)}건`) + (resting ? ' · 한도 초과로 쉬는 중' : '');
            itsUse.tip = `${u.month} · API마다 한도 ${n(u.limit)}건 · 영상 모으기는 ${n(stop.cctv)}건, 지도·길 찾기는 ${n(stop.map)}건에서 스스로 멈춥니다\n`
                + list.map(([, a]) => `${a.name} ${n(a.used)}건 (이 서버가 센 것 ${n(a.counted)})${a.resting_min ? ` · ${a.resting_min}분 쉬는 중` : ''}`).join('\n')
                + (u.seed_at ? `\n${u.seed_at}에 교통정보센터 화면의 숫자로 맞추고 그 뒤로 센 것을 더함` : '\n이 서버가 켜진 뒤부터 센 것 (그 전 몫은 settings.json의 its_month_seed로 맞춘다)')
                + `\n쓰는 곳: ${Object.entries(u.by || {}).map(([k, v]) => `${k} ${n(v)}`).join(' · ') || '없음'}`
                + (u.forecast ? (u.forecast.sections ? `\n교통예측 구간 ${u.forecast.sections}개 · 링크 ${n(u.forecast.links)}개 (${u.forecast.built})` : u.forecast.busy ? '\n교통예측 구간 표를 만드는 중' : '') : '')
                + (u.refused_at ? `\n마지막 한도 초과 답: ${u.refused_at}` : '');
        } catch (e) { /* 서버를 다시 켜기 전(주소 없음)이거나 잠깐 실패 — 다음 차례에 */ }
        const box = el('at-its-use'); if (box) { box.textContent = itsUse.text || ''; box.title = itsUse.tip || ''; }
    }
