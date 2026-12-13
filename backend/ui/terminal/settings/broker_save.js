    async function tossSave(clear) {
        const vals = {}; TOSS_KEYS.forEach(([k]) => { const el = $('toss-' + k); vals[k] = clear ? '' : (el ? el.value.trim() : ''); });
        const names = Object.keys(vals).filter((k) => clear || vals[k]);
        if (!names.length) { tossMsg = '넣을 값이 없습니다 (빈 칸은 그대로 둡니다)'; tossPaint(); return; }
        try {
            for (const k of names) await tossPost('keys', { name: k, value: vals[k] });
            names.forEach((k) => { const el = $('toss-' + k); if (el) el.value = ''; });
            tossMsg = clear ? '열쇠 두 개를 서버에서 지웠습니다' : `넣었습니다: ${names.map((k) => k.replace('toss_', '')).join(' · ')} — '연결 시험'으로 확인하세요`;
        } catch (err) { tossMsg = `넣지 못했습니다: ${err.message}`; }
        tossLoad();
    }
