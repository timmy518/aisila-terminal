    const photo = (url) => (url ? `<img class="at-photo" src="${esc(url.replace(/^http:/, 'https:'))}?width=220" alt="" referrerpolicy="no-referrer">` : '');
    async function person(box, q) {
        box.innerHTML = `${photo(q.img)}<div class="at-acts"><button type="button" class="chip" data-a="country" data-iso="${esc(q.iso)}">${esc(q.country)} 전체 보기</button></div><div class="dim">관련 뉴스를 찾는 중...</div>`;
        try {
            const d = await getJSON(`${API}live/person?name=${encodeURIComponent(q.name)}&en=${encodeURIComponent(q.en || '')}`);
            if (!picked || picked.q !== q) return;
            box.innerHTML = `${photo(q.img)}<div class="at-acts"><button type="button" class="chip" data-a="country" data-iso="${esc(q.iso)}">${esc(q.country)} 전체 보기</button></div>`
                + (d.mine.length ? `<h4>터미널이 모은 뉴스 ${d.mine.length}건</h4>${newsRows(d.mine)}` : '') + `<h4>국내 언론 (최근 3일)</h4>${newsRows(d.home) || '<div class="dim">없음</div>'}<h4>해외 언론 (최근 3일)</h4>${newsRows(d.world) || '<div class="dim">없음</div>'}<div class="dim">직책과 사진은 Wikidata 기준이라 바뀐 직후에는 늦을 수 있습니다. 뉴스는 구글 뉴스 검색.</div>`;
        } catch (e) { box.innerHTML = '<div class="dim">뉴스를 받지 못했습니다.</div>'; }
    }
