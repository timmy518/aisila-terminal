    let airports = null;  // ICAO 부호 -> 공항 이름 (지난 비행 목록에 쓴다)
    async function airportName(code) {
        if (!code) return '?';
        try { if (!airports) { const body = await (sets['set/airports'] = sets['set/airports'] || getJSON(API + 'set/airports')), k = body.cols.indexOf('icao'), i = body.cols.indexOf('iata'), c = body.cols.indexOf('city'); airports = {}; body.rows.forEach((r) => { airports[r[k]] = `${r[i] || r[k]} ${r[c] || ''}`.trim(); }); } } catch (e) { airports = airports || {}; }
        return airports[code] || code;
    }
