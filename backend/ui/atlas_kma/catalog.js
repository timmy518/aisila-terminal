    const API = '/api/mkt/atlas/kma/';
    const KIND = { text: '표', json: '표', xml: '글', image: '그림', imgurl: '그림', file: '파일' };
    let box = null, items = null, cur = null, pick = { cat: '', q: '' }, onClose = null, onUse = null;
    const $ = (sel) => box.querySelector(sel);
    const num = (v) => Number(v).toLocaleString('en-US');
    const useText = (u) => `오늘 ${num(u.calls)} / ${num(u.limit.calls)}건 · ${(u.bytes / 1048576).toFixed(1)}MB / ${Math.round(u.limit.bytes / 1073741824)}GB · 자료실 ${num(u.lab_calls)} / ${num(u.lab.calls)}건 (1분 ${u.lab.minute}건까지)` + (u.stopped ? ' · 한도 보호로 멈춤' : '');
    function use(u) { if (!u) return; const b = $('.use'); if (b) b.textContent = useText(u); if (onUse) onUse(u); }

