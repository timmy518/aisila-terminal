    // 기상청 자료실 (대한민국 탭): 기상청 API허브의 API 목록에서 골라 불러 보는 화면. 지도 자리에 덮어 띄운다. 처음 열 때 atlas_kma.js를 받는다
    // 일본 지진 실시간 (일본 탭, 2026-10-22): 기상청 지진·쓰나미 정보를 지도 오른쪽 위에 띄운다. 처음 열 때 atlas_quake.js를 받는다
    function quakeView(on) {
        const b = el('at-quake'); if (!b) return;
        b.classList.toggle('on', !!on);
        if (on) script(API + 'file/atlas_quake.js').then(() => { if (b.classList.contains('on')) AtlasQuake.open({ map, root: el('at-map').parentNode, close: () => quakeView(false), ready: () => booted, auto: quakeAuto }); })
            .catch(() => { b.classList.remove('on'); el('at-msg').textContent = '지진·쓰나미 화면을 받지 못했습니다. 잠시 뒤 다시 눌러 주세요'; });
        else if (typeof AtlasQuake !== 'undefined') AtlasQuake.close();
    }
    // 지진 자동 확대를 할지: 레이어 목록 '지진' 분류의 켜기·끄기 칸(jp_autozoom). 그 칸이 없는 레이어 파일이면 늘 한다
    const quakeAuto = () => { const l = conf && conf.layers.find((x) => x.id === 'jp_autozoom'); return !l || swOn(l); };
    // 일본 탭 지켜보기 (2026-10-26 사용자 "지진창을 안열어도 일본탭에선 자동으로"): 기상청 새 지진 정보가 나오면 그곳으로 자동 확대
    // 일본 탭: 지진·쓰나미 전부 지켜보기 · 대한민국 탭(2026-10-27): 일본 동해·대한해협 쪽 쓰나미 경보/주의보만 지켜보다 자동 확대·알림
    function quakeWatch(region) {
        const on = region === 'jp' || region === 'kr';
        if (on) script(API + 'file/atlas_quake.js').then(() => { const r = regionOf(state.region)[0]; if ((r === 'jp' || r === 'kr') && AtlasQuake.watch) AtlasQuake.watch(true, { map, root: el('at-map').parentNode, ready: () => booted, openWindow: () => quakeView(true), auto: quakeAuto, region: r }); }).catch(() => { /* 다음에 일본·대한민국 탭에 들어올 때 다시 */ });
        else if (typeof AtlasQuake !== 'undefined' && AtlasQuake.watch) AtlasQuake.watch(false);
    }
