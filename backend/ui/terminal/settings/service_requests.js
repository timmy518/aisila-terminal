    async function optKeysLoad() {
        try { optState = await getJSON('/api/mkt/options/status'); } catch (err) { optState = /404/.test(err.message) ? false : optState; }
        optPaint();
    }
    async function optPost(name, value) {
        const res = await fetch('/api/mkt/options/keys', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, value }) });
        if (res.status === 401) { location.href = '/login'; throw new Error('로그인이 풀렸습니다'); }
        if (res.status === 404 || res.status === 405) throw new Error('서버를 다시 시작해야 합니다 (market.py)');
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `${res.status}`);
        return data;
    }
