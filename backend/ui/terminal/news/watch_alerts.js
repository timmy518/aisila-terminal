    function beep() {
        if (!SET.watchSound) return;
        try {
            if (!watch.audio) watch.audio = new (window.AudioContext || window.webkitAudioContext)();
            const ctx = watch.audio, o = ctx.createOscillator(), g = ctx.createGain();
            o.frequency.value = 880; g.gain.value = 0.08; o.connect(g); g.connect(ctx.destination); o.start();
            g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.25); o.stop(ctx.currentTime + 0.25);
        } catch (err) { /* 소리를 못 내는 환경 */ }
    }
    function renderWatchBtn() {
        const btn = $('btn-watch'), fresh = watch.hits.filter((h) => h.at > Date.now() - 3600000).length;
        btn.hidden = !SET.watchOn; btn.textContent = fresh ? `감시 ${fresh}` : '감시'; btn.classList.toggle('on', fresh > 0);
    }
    function toast(h) {
        const box = $('watch-toast'), el = document.createElement('a');
        el.className = 'watch-item'; el.href = h.link; el.target = '_blank'; el.rel = 'noopener noreferrer';
        el.innerHTML = `<b>${esc(h.word)}</b> <span>${esc(h.src)} · ${ago(h.ts)}</span><br>${esc(h.title)}`;
        box.prepend(el);
        while (box.children.length > 4) box.lastChild.remove();
        setTimeout(() => el.remove(), 15000);
    }
