    function kmaLab(on) {
        const box = el('at-kma-box'); if (!box) return;
        box.hidden = !on; el('at-kma').classList.toggle('on', !!on);
        if (on) script(API + 'file/atlas_kma.js').then(() => AtlasKma.open(box, () => kmaLab(false), kmaUse)).catch(() => { box.innerHTML = '<div class="empty">자료실 화면을 받지 못했습니다. 잠시 뒤 다시 눌러 주세요.</div>'; });
    }
    // 기상청 하루 사용량 (서버가 센 것: 호출 수·받은 용량). 대한민국 탭의 레이어 목록 아래에 보인다. given: 방금 받은 사용량이 있으면 그것으로
    async function kmaUse(given) {
        if (!conf || state.region !== 'kr' || !conf.keys.kma_key) { kmaUse.text = ''; if (el('at-kma-use')) el('at-kma-use').textContent = ''; return; }
        kmaUse.at = Date.now();
        try {
            const u = given || await getJSON(API + 'kma/usage'), n = (v) => v.toLocaleString('en-US'), mb = u.bytes / 1048576;
            kmaUse.text = `기상청 오늘 ${n(u.calls)} / ${n(u.limit.calls)}건 · ${mb >= 100 ? Math.round(mb) : mb.toFixed(1)}MB / ${Math.round(u.limit.bytes / 1073741824)}GB` + (u.stopped ? ' · 한도 보호로 멈춤' : '');
            kmaUse.tip = `한국 시각 ${u.day} · ${n(u.stop.calls)}건 또는 ${(u.stop.bytes / 1073741824).toFixed(1)}GB에서 스스로 멈춥니다 · 자료실 ${n(u.lab_calls)}건\n` + Object.entries(u.by).map(([k, v]) => `${k} ${n(v[0])}건 ${(v[1] / 1048576).toFixed(1)}MB`).join(' · ') + (u.last_error ? `\n마지막 오류: ${u.last_error}` : '');
        } catch (e) { /* 다음 차례에 다시 */ }
        const box = el('at-kma-use'); if (box) { box.textContent = kmaUse.text || ''; box.title = kmaUse.tip || ''; }
    }
