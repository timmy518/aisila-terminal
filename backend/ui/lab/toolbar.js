
    // ---------------------------------------------------------------- 가운데: 차트
    function panesInUse() { return [...new Set(ws.items.filter((it) => it.show && F.isSeries(valueOf(it))).map((it) => it.pane))].sort(); }
    function renderBar() {
        const c = ws.compare, v = ws.view && ws.view.on, vk = v && VIEWS.find((x) => x[0] === ws.view.kind);
        el('lab-sub').textContent = v ? `보기 · ${vk ? vk[1] : ''}${ws.view.kind === 'corr' ? ' (표는 아래에)' : ''}` : c.on ? '구간 대조 · 가로축은 기준일부터 지난 기간' : '휠로 확대·축소, 끌어서 이동, 두 번 누르면 전체';
        el('lab-period').style.display = el('lab-logs').style.display = c.on || (v && ws.view.kind !== 'corr') ? 'none' : '';
        const axes = (n) => axesIn(n), nameOf = axisLabel;
        el('lab-logs').innerHTML = (panesInUse().length ? '<label>로그 축</label>' : '') + panesInUse().map((n) => axes(n).map((s) => `<button type="button" class="chip${ws.logs[n + s] ? ' on' : ''}" data-log="${n + s}" `
            + `title="${n}칸의 ${nameOf(s)} 축을 로그 눈금으로 (0 이하의 값은 그려지지 않는다)">${n}칸${axes(n).length > 1 ? ' ' + nameOf(s) : ''}</button>`).join('')).join('');
    }
