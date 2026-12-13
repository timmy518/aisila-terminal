    const tickSubs = new Map();  // 실시간 차트가 보는 종목 -> 틱을 받을 함수들

    // 종목 하나의 실시간 틱을 받는다. 돌려주는 함수를 부르면 그만 받는다
    function watchTick(sym, fn) {
        if (!tickSubs.has(sym)) tickSubs.set(sym, new Set());
        tickSubs.get(sym).add(fn);
        if (!stockWs) connectStocks([]); else if (stockWs.readyState === 1) stockWs.send(JSON.stringify({ subscribe: [sym] }));
        return () => { const set = tickSubs.get(sym); if (set) { set.delete(fn); if (!set.size) tickSubs.delete(sym); } };
    }

    // 스트림 메시지는 base64로 싼 protobuf. 필요한 필드만 읽는다 (1: 종목, 2: 가격, 3: 체결 시각, 9: 그날 누적 거래량, 22: 마지막 체결 수량)
    function decodeTick(b64) {
        const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
        const view = new DataView(bytes.buffer);
        const tick = {};
        let i = 0;
        const varint = () => { let v = 0, shift = 0, b; do { b = bytes[i++]; v += (b & 0x7f) * 2 ** shift; shift += 7; } while (b & 0x80); return v; };
        while (i < bytes.length) {
            const tag = varint(), field = Math.floor(tag / 8), type = tag % 8;
            if (type === 0) { const v = varint(); if (field === 7) tick.hours = v; else if (field === 3) tick.time = v / 2; else if (field === 9) tick.vol = v / 2; else if (field === 22) tick.size = v / 2; }  // 시각·거래량·수량은 지그재그 부호화 (양수라 절반이 곧 값)
            else if (type === 1) i += 8;
            else if (type === 2) { const len = varint(); if (field === 1) tick.sym = new TextDecoder().decode(bytes.subarray(i, i + len)); i += len; }
            else if (type === 5) { if (field === 2) tick.price = view.getFloat32(i, true); i += 4; }
            else break;
        }
        return tick;
    }

