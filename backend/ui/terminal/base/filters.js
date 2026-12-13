    function chips(containerId, options, current, onPick) {
        const box = $(containerId);
        box.innerHTML = options.map(([value, label]) => `<button type="button" class="chip${value === current ? ' on' : ''}" data-v="${value}">${label}</button>`).join('');
        box.onclick = (ev) => {
            const btn = ev.target.closest('.chip');
            if (!btn) return;
            box.querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b === btn));
            onPick(btn.dataset.v);
        };
    }

    // 여러 개를 함께 고를 수 있는 단추 묶음 (뉴스 분류). 값은 'all' 또는 'market,war'처럼 고른 것을 쉼표로 이은 글이다.
    // 분류 단추는 누를 때마다 켜지고 꺼진다. '전체'를 누르거나 고른 것을 다 끄면 전체로 돌아가고, 전부 다 켜도 전체와 같으므로 전체로 바꾼다
    function multiChips(containerId, options, current, onPick) {
        const box = $(containerId), known = options.map(([value]) => value).filter((value) => value !== 'all');
        const picked = new Set(String(current).split(',').filter((value) => known.includes(value)));
        const paint = () => box.querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b.dataset.v === 'all' ? !picked.size : picked.has(b.dataset.v)));
        box.innerHTML = options.map(([value, label]) => `<button type="button" class="chip" data-v="${value}"${value === 'all' ? '' : ' title="여러 개를 함께 고를 수 있습니다. 다시 누르면 빠집니다"'}>${label}</button>`).join('');
        paint();
        box.onclick = (ev) => {
            const btn = ev.target.closest('.chip');
            if (!btn) return;
            const value = btn.dataset.v;
            if (value === 'all') picked.clear();
            else if (!picked.delete(value)) picked.add(value);
            if (picked.size === known.length) picked.clear();
            paint();
            onPick(picked.size ? known.filter((v) => picked.has(v)).join(',') : 'all');
        };
    }
    // 고른 분류에 드는 기사인가. cats는 multiChips가 주는 값
    const catPicker = (cats) => { const set = cats === 'all' ? null : new Set(cats.split(',')); return (n) => !set || set.has(n.cat); };
