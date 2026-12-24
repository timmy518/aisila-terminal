// Pure directory operations. A search never invokes a provider.
const cleanTerm = value => String(value || '').normalize('NFKC').toLowerCase().replace(/[\s._·:+/-]+/g, '');
const keywords = q => q.trim().split(/\s+/).map(cleanTerm).filter(Boolean);
function matches(query, haystack) {
    return keywords(query).every(token => haystack.includes(token));
}
function indexCards(cards) {
    return new Map(cards.map(c => [c.id, cleanTerm([
        c.id, c.name, c.cat, c.theme, c.code, c.grade, c.screen, c.a, c.b, c.join, c.peer, c.guard
    ].join('|'))]));
}
function validSelection(value, source) {
    try {
        const saved = JSON.parse(value);
        if (Array.isArray(saved)) return new Set(saved.filter(key => source.has(key)));
    } catch {}
    return new Set();
}
function selectCards(rows, index, f, favorites) {
    const terms = keywords(f.q);
    return rows.filter(c => (!f.saved || favorites.has(c.id))
        && (!f.screen || c.screen === f.screen) && (!f.grade || c.grade === f.grade)
        && (!f.theme || c.theme === f.theme) && (!f.list || c.id.startsWith(f.list))
        && terms.every(token => index.get(c.id).includes(token)));
}
