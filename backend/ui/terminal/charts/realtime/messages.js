    function readCryptoEvent(live, iv, ev, onBar, onDeal) {
        const msg = JSON.parse(ev.data);
        if (live.kind === 'hl') {
            if (msg.channel === 'trades') (msg.data || []).forEach((t) => { if (t.coin === live.sym) onDeal(+t.px); });
            else if (msg.channel === 'candle' && msg.data && msg.data.s === live.sym && msg.data.i === iv) onBar(msg.data.t / 1000, +msg.data.o, +msg.data.h, +msg.data.l, +msg.data.c, +msg.data.v);
            return;
        }
        const d = msg.data; if (!d) return;
        if (d.e === 'aggTrade') onDeal(+d.p);
        else if (d.k) onBar(d.k.t / 1000, +d.k.o, +d.k.h, +d.k.l, +d.k.c, +d.k.v);
    }
