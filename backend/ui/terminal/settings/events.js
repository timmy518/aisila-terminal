    $('set-box').addEventListener('click', (ev) => {
        const t = ev.target.closest('[data-set],[data-key],[data-a]'); if (!t) return;
        if (t.dataset.set) {
            SET[t.dataset.set] = !SET[t.dataset.set];
            if (t.dataset.set === 'watchOn' && SET.watchOn) SET.watchSince = Date.now();  // 켠 뒤에 들어온 기사만 알린다
            saveSet(); renderSettings(); renderNews(); renderAllNews(); renderWatchBtn(); return;
        }
        if (t.dataset.key) { setCapture = setCapture === t.dataset.key ? null : t.dataset.key; renderSettings(); return; }
        if (t.dataset.a === 'keys-reset') { SET.keys = {}; saveSet(); renderSettings(); }
        else if (t.dataset.a === 'watch-clear') { watch.hits = []; store.set('watchHits', '[]'); renderSettings(); renderWatchBtn(); }
        else if (t.dataset.a === 'pop') popOut();
        else if (t.dataset.a === 'toss-save') tossSave(false);
        else if (t.dataset.a === 'toss-test') tossTest();
        else if (t.dataset.a === 'toss-clear') { if (confirm('토스증권 열쇠 두 개(client_id · client_secret)를 서버에서 지울까요?')) tossSave(true); }
        else if (t.dataset.a === 'opk-save') optSave();
        else if (t.dataset.a.startsWith('opk-del:')) optDel(t.dataset.a.slice(8));
    });
    $('set-box').addEventListener('input', (ev) => { if (ev.target.id === 'set-words') { SET.watchWords = ev.target.value; saveSet(); } });
    $('set-close').onclick = () => toggleSettings(false);
    $('btn-set').onclick = () => toggleSettings(true);
    $('btn-pop').onclick = () => popOut();
    $('btn-watch').onclick = () => toggleSettings(true, 'watch');
