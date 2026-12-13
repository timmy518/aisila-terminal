    new ResizeObserver(renderHeat).observe($('heat'));
    every(10, loadQuotes);
    every(60, loadMap, ['market', 'map']);
    every(30, loadNews, ['market']);
    every(30, loadAllNews, ['news']);
    every(60, loadSocial, ['news']);  // '소셜·OSINT'를 보고 있을 때만 실제로 받는다
    every(60, watchPoll);
    every(3600, loadCalendar, ['market']);
    every(3600, loadEarnings, ['map']);
    every(10, krTick, ['map']);  // 지도 페이지에서 한국(코스피 200·코스닥 150)을 고른 때만 실제로 받는다 — 장중 10초 · 그 밖 5분
    every(300, loadMacro, ['macro']);
    every(120, loadRegion, ['macro']);  // 미국이 아닌 지역을 보고 있을 때만 받는다 (서버가 5분 동안 붙잡아 두므로 자주 물어도 출처로는 5분에 한 번 간다)
    every(3, loadRegionLive, ['macro']);  // 한국·일본·중국·유럽 화면을 보고 있을 때만: 장중에 바뀌는 칸을 3초마다
    every(30, rsRefresh, ['research']);
    connectTape();
    relayLoop();  // Yahoo 대신 받기 (직접 연결이 안 되는 브라우저에서만 실제로 돈다)
    krLoop();  // 한국 지도 실시간 줄 (지도 페이지에서 한국을 보는 장중에만 실제로 받는다, 11-06)
    setInterval(renderLive, 150);
    setInterval(rotateTape, 400);  // 테이프는 0.4초에 한 종목씩 차례로 띄운다
