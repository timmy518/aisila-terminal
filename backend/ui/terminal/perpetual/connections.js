
    // 끊기면 3초 뒤 다시 붙는다. 이 페이지를 떠나면(dvStop) 다시 붙지 않는다
    function dvOpen(name, url, onMessage, onOpen) {
        dvClose(name);
        dvWanted[name] = url;
        const ws = dvSockets[name] = new WebSocket(url);
        ws.onopen = () => { if (dvSockets[name] === ws && onOpen) onOpen(ws); };
        ws.onmessage = (ev) => { if (dvSockets[name] === ws) onMessage(JSON.parse(ev.data)); };
        ws.onerror = () => ws.close();
        ws.onclose = () => {
            if (dvSockets[name] !== ws) return;  // 일부러 닫았거나 이미 새 연결로 바뀐 경우
            delete dvSockets[name];
            setTimeout(() => { if (dvWanted[name] === url && !dvSockets[name]) dvOpen(name, url, onMessage, onOpen); }, 3000);
        };
    }
    function dvClose(name) {
        const ws = dvSockets[name];
        delete dvSockets[name]; delete dvWanted[name];
        if (ws) ws.close();
    }
