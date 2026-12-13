
    // ---------------------------------------------------------------- 시작

    // 탭이 가려져 있으면 갱신을 쉬고, 다시 보이면 밀린 것만 갱신한다
    // pages를 주면 그 페이지를 보고 있을 때만 돈다
    const jobs = [];
    function every(seconds, loader, pages) {
        const job = { loader, pages, interval: seconds * 1000, last: 0 };
        jobs.push(job);
        runJob(job);
    }
    function runJob(job) {
        if (job.pages && !job.pages.includes(PAGES[pageIdx].id)) return;
        if (document.hidden || Date.now() - job.last < job.interval - 500) return;
        job.last = Date.now();
        job.loader().catch((err) => console.warn(err));
    }
    setInterval(() => { jobs.forEach(runJob); checkTapeFallback(); checkKrTape(); updateTapeHead(); syncMapLive(); syncKrLive(); }, 1000);
    document.addEventListener('visibilitychange', () => { jobs.forEach(runJob); syncMapLive(); });
