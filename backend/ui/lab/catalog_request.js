    const loadCatalog = () => getJSON('/api/mkt/lab/catalog').then((c) => { catalog = c; renderCatalog(); }).catch(() => { msg = '자료 목록을 받지 못했습니다'; renderCatalog(); });
