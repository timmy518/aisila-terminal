    function yahooLatency(sym, data, nameBox, say) {
        const title = `${sym} ${data.name && data.name !== sym ? data.name : ''}`.trim();
        let late = data.delay != null ? data.delay : /=F$/.test(sym) || sym === 'DX-Y.NYB' ? 10 : sym === '^VIX' ? 15 : 0;  // 몇 분 늦게 오는 값인지 (0: 실시간). 서버가 재 준 값, 옛 서버면 부류로 짐작
        const showName = () => { nameBox.innerHTML = esc(title) + (late ? ' <i class="rt-late" title="무료 출처가 이 종목의 값을 늦게 줍니다 (실시간 출처 없음)">(지연)</i>' : ''); };
        const idle = () => say(late ? `Yahoo · 약 ${late}분 지연` : '틱을 기다리는 중', false);
        showName();
        let yahooTicks = 0;
        function update(delay) {
            if (delay != null && delay !== late) {
                late = delay;
                showName();
            }
        }
        function tickStatus(tick, seen) {
            // 늦게 오는 값인지 다시 잰다: 실시간 출처(구글·네이버·체결)가 값을 주면 실시간. Yahoo 틱은 그 시각이 얼마나 지났는지로 (붙자마자 오는 첫 틱은 지난 체결이라 재지 않는다)
            let now = late;
            if (tick.src && tick.src !== 'y') now = 0;
            else if (tick.time > 1e12 && yahooTicks++ > 0) { const lag = Math.round((Date.now() - tick.time) / 60000); now = lag >= 8 && lag <= 45 ? lag : lag < 3 ? 0 : late; }
            update(now);
            if (late) say(`Yahoo · 약 ${late}분 지연`, false); else say('● 실시간 · ' + liveNames(seen), true);
        }
        return {idle, update, tickStatus};
    }
