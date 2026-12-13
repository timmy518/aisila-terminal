
    // 자동 번역이 안 된 제목만 서버에 다시 요청한다. 서버가 뒤에서 번역하는 동안 3초마다 진행 상황을 묻는다
    async function requestTranslation() {
        if (trBusy) return;
        trBusy = true; trMsg = '번역 요청 중...'; renderNewsBar();
        try {
            const res = await fetch('/api/mkt/translate', { method: 'POST' });
            if (!res.ok) { trMsg = '서버를 재시작해야 쓸 수 있습니다'; return; }
            const started = await res.json();
            if (!started.ok) { trMsg = started.message; return; }
            for (let i = 0; i < 80; i++) {  // 길어도 4분
                await new Promise((resolve) => setTimeout(resolve, 3000));
                const now = await getJSON('/api/mkt/translate');
                trMsg = `번역 ${started.pending - now.pending}/${started.pending}`; renderNewsBar();
                if (now.busy) continue;
                const errors = Object.entries(now.errors).map(([engine, why]) => `${engine} ${why}`).join(', ');
                trMsg = now.pending ? `${now.pending}건은 번역하지 못했습니다${errors ? ' · ' + errors : ''}` : '';
                break;
            }
            await loadNews();
        } catch (err) { trMsg = '번역 요청에 실패했습니다'; console.warn(err); }
        finally { trBusy = false; renderNewsBar(); }
    }

