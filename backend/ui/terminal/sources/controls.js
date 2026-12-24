const root = $('page-osint'), main = $('os-main'), modal = $('os-detail');
const favoritesKey = 'aisila.publicSources.favorites.v1';
const fresh = () => ({q:'', grade:'', theme:'', screen:'', list:'', region:'', access:'', saved:false});
let data, sources, index, favorites, filters = fresh(), view = 'library', page = 1;
let loading, noticeTimer, historyStack = [];
const views = new Map(), actions = new Map(), sections = [];
const size = 24;
const button = (text, action, value = '', cls = '', pressed) =>
    `<button type="button" data-osa="${esc(action)}" data-key="${esc(value)}" class="${cls}"${
        pressed === undefined ? '' : ` aria-pressed="${!!pressed}"`}>${esc(text)}</button>`;
const flag = value => `<span class="os-flag">${esc(value)}</span>`;
const pair = (k, text) => `<dt>${esc(k)}</dt><dd>${esc(text)}</dd>`;
const unique = a => [...new Set(a)].sort((a,b) => a.localeCompare(b, 'ko'));
const summary = (name, values, selected) =>
    `<label>${esc(name)}<select data-os-filter="${values[0]}"><option value="">전체</option>`
    + values.slice(1).map(item => {
        const [key, label] = Array.isArray(item) ? item : [item, item];
        return `<option value="${esc(key)}"${key === selected ? ' selected' : ''}>${esc(label)}</option>`;
    }).join('') + '</select></label>';
function notice(message) {
    clearTimeout(noticeTimer);
    $('os-note').textContent = message;
    noticeTimer = setTimeout(() => { $('os-note').textContent = ''; }, 5000);
}
function renderTabs() {
    $('os-tabs').innerHTML = [...views].map(([k, tab]) =>
        usingSnapshot && serverViews.has(k)
            ? '<button type="button" disabled title="서버 연결 후 사용할 수 있습니다">'+esc(tab.label())+'</button>'
            : button(tab.label(), 'tab', k, '', k === view)).join('');
    const bar=$('os-tabs'), current=bar.querySelector('[aria-pressed="true"]');
    if (current && bar.scrollWidth>bar.clientWidth) {
        const rect=current.getBoundingClientRect(), area=bar.getBoundingClientRect();
        if(rect.right>area.right||rect.left<area.left)
            bar.scrollLeft+=rect.left-area.left+(rect.width-area.width)/2;
    }
}
function top() {
    if (root.clientHeight >= root.scrollHeight && root.getBoundingClientRect().top < 0) root.scrollIntoView();
    root.scrollTop = 0;
}
function show(name = view, reset = true) {
    if (usingSnapshot && serverViews.has(name)) return notice('서버 재시작 후 다시 연결하세요.');
    if (modal.open) modal.close();
    if(view==='local'&&name!==view) { $('os-local')?.dispose?.(); localCard=''; }
    view = name;
    if (reset) { top(); page = 1; }
    renderTabs();
    views.get(view).render();
}
function pager(count) {
    const n = Math.max(1, Math.ceil(count / size));
    page = Math.max(1, Math.min(n, page));
    return `<div class="os-row os-count"><strong role="status">${count.toLocaleString('ko-KR')}개</strong>
        <div class="os-actions">${page > 1 ? button('← 이전', 'page', page-1) : ''}
        <span>${page} / ${n}</span>${page < n ? button('다음 →','page',page+1) : ''}</div></div>`;
}
const favButton = k => button(favorites.has(k) ? '★ 저장됨' : '☆ 즐겨찾기', 'save', k, '', favorites.has(k));
const cardButton = k => button(sources.get(k).name, 'card', k);
const blocks = [], extras = [];
actions.set('page', value => { page = Number(value); top(); views.get(view).results(); });
actions.set('tab', value => show(value));
