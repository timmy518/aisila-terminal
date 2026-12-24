root.addEventListener('click', event => {
    const el = event.target.closest('[data-osa]');
    if (el && root.contains(el)) actions.get(el.dataset.osa)?.(el.dataset.key, el);
});

const serverViews = new Set(['lookup', 'history', 'plans']);
let usingSnapshot = false;
async function directory() {
    try {
        return await getJSON(endpoint+'catalog');
    } catch (error) {
        // Only a missing route on an older server warrants the embedded directory.
        if (error.message !== endpoint+'catalog 404') throw error;
        if (typeof DecompressionStream !== 'function') throw error;
        const bytes = Uint8Array.from(atob(packedDirectory), c => c.charCodeAt(0));
        const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
        const result = await new Response(stream).json();
        usingSnapshot = true;
        return result;
    }
}
function installDirectory(result) {
    sources = new Map(result.cards.map(c => [c.id,c]));
    index = indexCards(result.cards);
    favorites = validSelection(store.get(favoritesKey,'[]'),sources);
    data = result;
    $('os-offline').hidden = !usingSnapshot;
    show(view);
}
async function open() {
    if (loading) return loading;
    if (data) return;
    main.innerHTML = '<div class="os-box" role="status">출처 목록을 불러오는 중입니다.</div>';
    loading = directory().then(async result => {
        if (!usingSnapshot) await serviceList();
        installDirectory(result);
    }).catch(error => {
        data = null;
        const message = error.message === endpoint+'catalog 404'
            ? '서버에 OSINT API가 아직 없습니다. 컨테이너 재시작 후 다시 시도하세요.'
            : '목록을 불러오지 못했습니다. 로그인 상태와 연결을 확인하세요.';
        main.innerHTML = '<div class="os-box os-error">'+message+' '+button('다시 시도','retry')+'</div>';
    }).finally(()=>{ loading=null; });
    return loading;
}
actions.set('retry',open);
actions.set('reconnect',async (_, el) => {
    if (el.disabled || !usingSnapshot) return;
    el.disabled = true;
    try {
        const result = await getJSON(endpoint+'catalog');
        await serviceList();
        usingSnapshot = false;
        installDirectory(result);
        notice('서버와 연결되었습니다.');
    } catch {
        notice('아직 연결되지 않았습니다. 서버와 로그인 상태를 확인하세요.');
    } finally {
        el.disabled = false;
    }
});
