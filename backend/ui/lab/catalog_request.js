    let catalogFailed = false, catalogPending = false;

    async function loadCatalog() {
        if (catalogPending) return;
        catalogPending = true;
        catalogFailed = false;
        renderCatalog();
        try {
            const result = await getJSON('/api/mkt/lab/catalog');
            if (!Array.isArray(result?.groups) || result.groups.some(group => !Array.isArray(group?.items))) {
                throw new Error('Invalid catalog');
            }
            catalog = result;
        } catch {
            catalog = null;
            catalogFailed = true;
        } finally {
            catalogPending = false;
        }
        renderCatalog();
    }
