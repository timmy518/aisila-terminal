    const URL_ = '/api/mkt/atlas/quake/alerts', SEEN = 'quakeAlertSeen', ASK = 'quakeAlertAsk', EVERY = 15000, FRESH_S = 5 * 60;
    const h = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const store = { get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* 저장 못 함 */ } } };
    let busy = false, stop = false, rules = [], first = true, box = null;

