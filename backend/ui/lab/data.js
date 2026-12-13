
    // ---------------------------------------------------------------- 자료 받기와 공식 계산
    async function fetchSeries(key) {
        if (data.has(key) || key.startsWith('paste:')) return;
        try {
            const res = await fetch('/api/mkt/lab/series?key=' + encodeURIComponent(key), { cache: 'no-store' });
            if (!res.ok) { let why = ''; try { why = (await res.json()).detail || ''; } catch (e) { /* 설명 없는 응답 */ } throw new Error(why === 'Not Found' ? '서버를 다시 켜야 합니다' : why || `서버 응답 ${res.status}`); }
            data.set(key, await res.json()); failed.delete(key);
        } catch (err) { failed.set(key, `받지 못했습니다 — ${err.message} (눌러서 다시 시도)`); }
    }
    // 새로 들어온 자료를 어느 칸·어느 축에 둘지 고른다: 값의 크기가 비슷한 자료끼리만 같은 축을 쓰게 한다 (나중에 왼쪽 목록에서 바꿀 수 있다)
    function scaleOf(s) {
        const step = Math.max(1, Math.floor(s.v.length / 1500)), sample = s.v.filter((v, i) => i % step === 0 && isFinite(v));
        return sample.length ? [F.stats.quantile(sample, 0.05), F.stats.quantile(sample, 0.95)] : null;
    }
