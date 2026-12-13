
    const dvById = new Map();  // 'bn:BTCUSDT' -> { id, venue, sym, name(한글 이름, 없으면 빈칸), main, crypto }
    function dvAdd(venue, sym, name, crypto) {
        const id = venue + ':' + sym;
        let item = dvById.get(id);
        if (!item) { item = { id, venue, sym, name: '', main: false, crypto: false }; dvById.set(id, item); }
        if (name) Object.assign(item, { name, main: PERP_PIN.has(id), crypto: !!crypto });
        return item;
    }
    PERP_MAIN.forEach(([name, venue, sym, crypto]) => dvAdd(venue, sym, name, crypto));
    const dvFromId = (id) => { const at = id.indexOf(':'); return at > 0 && DV_VENUE[id.slice(0, at)] ? dvAdd(id.slice(0, at), id.slice(at + 1)) : null; };

    let dvItem = dvFromId(store.get('dvPick', '')) || dvById.get('bn:BTCUSDT'), dvSelAt = 0;
    let dvTapeMode = store.get('dvTapeMode', 'one'), dvSort = store.get('dvSort', 'vol'), dvVenue = store.get('dvVenue', 'all'), dvFilter = '';
    const dvQuote = {};  // 'bn:XAUUSDT' -> { px, prev(24시간 전), vol(24시간 대금), mark, index, funding, nextFunding, oi, last, lastBuy, dp }
    let dvBook = null, dvTrades = [], dvAll = [], dvSeen = new Set(), dvOiAt = 0, dvListAt = 0, dvHlAt = 0, hlSubs = new Set();
    const dvDirty = { list: true, book: true, tape: true, stats: true, liq: true };
    const dvSockets = {}, dvWanted = {};  // 이름 -> 소켓, 이름 -> 붙어 있어야 할 주소
    const dvKey = () => dvItem.id;
    const dvQ = (key) => dvQuote[key] || (dvQuote[key] = {});
    const dvTicker = (item) => item.sym.replace(/^xyz:/, '');
