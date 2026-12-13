    async function getJSON(url) {
        const res = await fetch(url, { cache: 'no-store' });
        if (res.status === 401) { location.href = '/login'; throw new Error(`${url} 401`); }  // 로그인이 풀렸다 (기한이 지났거나 다른 기기에서 계정을 바꿨다)
        if (!res.ok) throw new Error(`${url} ${res.status}`);
        return res.json();
    }

