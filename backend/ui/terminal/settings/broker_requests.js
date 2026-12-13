    async function tossLoad() {
        try { tossState = await getJSON('/api/mkt/toss/status'); } catch (err) { tossState = /404/.test(err.message) ? false : tossState; }
        tossPaint();
    }
    async function tossPost(path, body) {
        const res = await fetch('/api/mkt/toss/' + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
        if (res.status === 401) { location.href = '/login'; throw new Error('로그인이 풀렸습니다'); }
        if (res.status === 404) throw new Error('서버를 다시 시작해야 합니다 (toss.py)');
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `${res.status}`);
        return data;
    }
