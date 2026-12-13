    // ---------------------------------------------------------------- 지도 탭 바꾸기
    function paintRegion() {
        const r = regionOf(state.region);
        el('at-regions').querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b.dataset.region === r[0]));
        const need = r[0] !== 'world' && !ownBases(r[0]) && conf.regions && conf.regions[r[0]] ? (conf.regions[r[0]].bases.find((b) => b.need) || {}).need : '';
        el('at-region-note').textContent = !r[3] ? '' : need ? `${r[1]} 전용 지도는 열쇠(${need})를 넣으면 켜집니다 · 그때까지는 전세계 지도를 임시로 씁니다`
            : `${r[3]} · 이 나라 지도만 따로 받아 씁니다 · ` + (presetOf(r[0]) ? `이 탭을 누를 때마다 전체 보기와 정해 둔 레이어 ${presetOf(r[0]).length}개로 돌아옵니다` : '탭을 다시 누르면 전체 보기로 · 켠 레이어는 탭마다 따로 기억합니다');
        el('at-tour').hidden = r[0] === 'jp';  // 사고 자동 순회는 한국 도로의 것이다
        el('at-globe').hidden = r[0] !== 'world';  // 지구본은 전세계 탭에서만
        el('at-kma').hidden = r[0] !== 'kr' || !conf.keys.kma_key; if (r[0] !== 'kr') kmaLab(false);
        if (el('at-quake')) { el('at-quake').hidden = r[0] !== 'jp'; if (r[0] !== 'jp') quakeView(false); quakeWatch(r[0]); }  // 지진 실시간은 일본 탭에서만 · 일본 탭에 있는 동안은 창을 안 열어도 지켜보다 자동 확대 (2026-10-26)  // 기상청 자료실은 대한민국 탭에서만
        kmaUse(); itsUse();
    }
