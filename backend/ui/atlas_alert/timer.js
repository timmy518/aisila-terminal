
    // 박자: 숨은 탭에서도 15초마다 (워커의 시계는 늦춰지지 않는다). 워커를 못 만들면 보통 시계로
    try {
        const w = new Worker(URL.createObjectURL(new Blob([`setInterval(() => postMessage(0), ${EVERY});`], { type: 'text/javascript' })));
        w.onmessage = poll;
    } catch (e) { setInterval(poll, EVERY); }
    setTimeout(poll, 3000);
