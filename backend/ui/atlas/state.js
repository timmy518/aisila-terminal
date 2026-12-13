    let map = null, conf = null, state = null, tab = 'detail', picked = null, hls = null, booted = false, moveTimer = 0, tipAt = 0;  // navOnly: 네비 전용 화면(/nav)으로 열렸다 (2026-10-18)
    const live = {}, sets = {}, loaded = {};  // 레이어별 상태 { rows, cols, at, busy, note, count } · 한 번만 받는 자료 · 불러온 라이브러리
    const el = (id) => document.getElementById(id), layer = (id) => conf.layers.find((l) => l.id === id);
    const save = () => { try { localStorage.setItem('atlasState', JSON.stringify(state)); } catch (e) { /* 저장 공간을 못 쓰는 환경 */ } };  // 네비 전용 화면은 관제 탭의 설정과 따로
    const script = (url) => (loaded[url] = loaded[url] || new Promise((done, fail) => { const n = document.createElement('script'); n.src = url; n.onload = done; n.onerror = () => { delete loaded[url]; fail(new Error('라이브러리를 받지 못함')); }; document.head.appendChild(n); }));
    const ago = (ts) => { const s = Date.now() / 1000 - ts, a = Math.abs(s), t = a < 90 ? `${Math.round(a)}초` : a < 5400 ? `${Math.round(a / 60)}분` : a < 129600 ? `${Math.round(a / 3600)}시간` : `${Math.round(a / 86400)}일`; return s >= 0 ? `${t} 전` : `${t} 뒤`; };
    const when = (ts) => (ts ? `${new Date(ts * 1000).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })} (${ago(ts)})` : '–');
    const fmt = (v, unit) => (unit === 'time' ? when(Number(v)) : v === '' || v == null ? '–' : `${typeof v === 'number' ? v.toLocaleString('en-US') : v}${unit ? ' ' + unit : ''}`);
