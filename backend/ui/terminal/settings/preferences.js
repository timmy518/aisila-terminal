
    // ---------------------------------------------------------------- 설정 (이 브라우저에 저장): 뉴스 묶기 · 낱말 감시 · 단축키 · 기준 시각
    const SET_KEYS = [['prev', '이전 탭', 'ArrowLeft'], ['next', '다음 탭', 'ArrowRight'], ['search', '찾기 칸으로 (뉴스·리서치·파생·무기한 선물·차트)', '/'], ['settings', '설정 열기', ','], ['pop', '지금 탭을 새 창으로', 'P'],
        ['full', '전체 화면', 'F'], ['theme', '테마 바꾸기', 'T'], ['orig', '뉴스 원문/번역', 'O'], ['watch', '감시 목록', 'W']];
    const SET_DEFAULT = { group: true, watchOn: false, watchWords: '', watchSound: true, watchSince: 0, asOf: true, keys: {} };
    const SET = Object.assign({}, SET_DEFAULT, (() => { try { return JSON.parse(store.get('settings', '{}')); } catch { return {}; } })());
    SET.keys = Object.assign({}, SET.keys || {});
    const saveSet = () => store.set('settings', JSON.stringify(SET));
    // 단축키의 기본값: 탭은 1~9와 0. 사용자가 바꾼 것은 SET.keys에 'tab:news' 같은 이름으로 든다. 빈 글이면 그 단축키를 끈 것
    // 10-28 분석 묶음으로 탭 순서가 바뀌어도 숫자는 예전 그대로 (리서치 5 · 매크로 6 · 랩 9), 전쟁은 기본 없음 — 설정에서 정한다
    const TAB_KEYS = { market: '1', news: '2', map: '3', atlas: '4', research: '5', macro: '6', deriv: '7', charts: '8', lab: '9', perp: '0' };
    const keyDefault = (id) => { if (id.startsWith('tab:')) return TAB_KEYS[id.slice(4)] || ''; const row = SET_KEYS.find((k) => k[0] === id); return row ? row[2] : ''; };
    const keyOf = (id) => (id in SET.keys ? SET.keys[id] : keyDefault(id));
    const keyText = (ev) => { const k = ev.key.length === 1 ? ev.key.toUpperCase() : ev.key; if (/^(Control|Shift|Alt|Meta)$/.test(k)) return ''; return (ev.ctrlKey ? 'Ctrl+' : '') + (ev.altKey ? 'Alt+' : '') + (ev.shiftKey && k.length > 1 ? 'Shift+' : '') + (k === ' ' ? 'Space' : k); };
    const hhmmss = (d) => `${hhmm(d)}:${pad(d.getSeconds())}`;
    // 자료의 기준 시각을 칸 제목 옆에 적는다 (설정에서 끌 수 있다). id: 그 칸 제목 안의 요소, ts: 유닉스 초 (없으면 지금)
    function asOf(id, ts) {
        const host = $(id); if (!host) return;
        let s = $(id + '-asof');
        if (!SET.asOf) { if (s) s.remove(); return; }
        if (!s) { s = document.createElement('span'); s.id = id + '-asof'; s.className = 'asof'; s.title = '이 칸의 자료를 서버가 만든(받은) 시각'; host.insertAdjacentElement('afterend', s); }
        s.textContent = ` · ${hhmmss(new Date((ts || Date.now() / 1000) * 1000))} 기준`;
    }

