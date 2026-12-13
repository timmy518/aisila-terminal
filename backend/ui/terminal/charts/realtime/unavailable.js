    function unavailableChart(box, nameBox, feed, opts, say, err) {
        const why = feed.kind === 'none' ? err.message : /404/.test(err.message) ? '이 이름은 무료 출처에서 찾지 못했습니다' : '봉을 받지 못했습니다 (서버를 다시 켰는지 확인)';
        nameBox.textContent = (opts && opts.symbol) || feed.sym;
        say('받을 수 없음', false);
        const note = box.querySelector('.rt').appendChild(document.createElement('div'));
        note.className = 'rt-none';
        note.innerHTML = `<span>${esc(why)}</span>` + (opts && opts.onWidget ? '<button type="button" class="chip">이 칸만 TradingView 위젯으로 보기</button>' : '');
        if (opts && opts.onWidget) note.querySelector('button').onclick = opts.onWidget;
    }
