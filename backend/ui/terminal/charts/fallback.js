
    // 풀이로 못 찾은 이름을 서버 검색(주식·펀드·지수·선물·환율·크립토, 국내 종목은 한글 이름)으로 찾는다. 없으면 null
    async function findSymbol(text, tried) {
        const q = text.replace(/^[A-Za-z_0-9]{2,12}:/, '').replace(/!/g, '').trim();
        try {
            const data = await getJSON('/api/mkt/search?scope=all&q=' + encodeURIComponent(q)), used = new Set(tried.map((x) => x.sym)), hit = data.rows.find((r) => !used.has(r.sym));
            return hit ? hit.sym : null;
        } catch (err) { return null; }
    }
