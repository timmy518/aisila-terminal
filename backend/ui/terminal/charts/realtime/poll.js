    function pollQuietCandles({sym, tf, data, box, reconcile, update, idle, lastTick, isClosed}) {
        // 틱이 오지 않는 종목(값을 늦게 주는 선물·해외 종목 등)은 봉 자료를 30초마다 다시 받아 끝부분을 맞춘다. 장이 닫혀 있으면 5분마다
        const refresh = async () => {
            if (isClosed() || document.hidden || !box.offsetParent || Date.now() - lastTick() < 30000) return;
            try {
                const fresh = await getJSON(`/api/mkt/candles?sym=${encodeURIComponent(sym)}&tf=${tf}`);
                if (isClosed()) return;
                reconcile(fresh.rows);
                update(fresh.delay);
                if (Date.now() - lastTick() > 90000) idle();
            } catch (err) { /* 다음 차례에 다시 */ }
        };
        const poll = setInterval(refresh, data.open === false ? 300000 : 30000);
        return () => clearInterval(poll);
    }
