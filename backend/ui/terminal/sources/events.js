root.addEventListener('click', event => {
    const el = event.target.closest('[data-osa]');
    if (el && root.contains(el)) actions.get(el.dataset.osa)?.(el.dataset.key, el);
});
async function open() {
    if (data) return;
    if (loading) return loading;
    main.innerHTML = '<div class="os-box" role="status">출처 목록을 불러오는 중입니다.</div>';
    loading = Promise.all([getJSON(endpoint+'catalog'),serviceList()]).then(([result]) => {
        sources = new Map(result.cards.map(c => [c.id,c]));
        index = indexCards(result.cards);
        favorites = validSelection(store.get(favoritesKey,'[]'),sources);
        data = result;
        show(view);
    }).catch(() => {
        data = null;
        main.innerHTML = '<div class="os-box os-error">목록을 불러오지 못했습니다. '+button('다시 시도','retry')+'</div>';
    }).finally(()=>{ loading=null; });
    return loading;
}
actions.set('retry',open);
