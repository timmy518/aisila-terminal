
    // ---------------------------------------------------------------- 자동 확대 (일본 탭 · 창이 닫혀 있어도)
    function zoomTo(kind, key, text, how) {
        zoomed.set(key, Date.now()); lastZoom = Date.now(); lastZoomText = text; lastZoomKind = kind;
        if (zoomed.size > 200) zoomed.delete(zoomed.keys().next().value);
        try { how(); } catch (e) { /* 지도가 바뀌는 중 */ }
    }
    const zoomByMag = (m) => Math.max(4.8, Math.min(7.2, 8.0 - 0.5 * (parseFloat(m) || 4)));
