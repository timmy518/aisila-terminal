
    // ---------------------------------------------------------------- 자료 받기
    function request(l) {
        if (l.kind === 'flights') { const b = map.getBounds(); return `live/flights?w=${b.getWest().toFixed(2)}&s=${b.getSouth().toFixed(2)}&e=${b.getEast().toFixed(2)}&n=${b.getNorth().toFixed(2)}`; }
        if (l.view === 'bbox') { const b = map.getBounds(); return `${l.src}?w=${b.getWest().toFixed(2)}&s=${b.getSouth().toFixed(2)}&e=${b.getEast().toFixed(2)}&n=${b.getNorth().toFixed(2)}&z=${map.getZoom().toFixed(1)}`; }
        if (l.view === 'point') { const c = map.getCenter(), far = map.getBounds().getNorthEast(), km = c.distanceTo(far) / 1000; return `${l.src}?lat=${c.lat.toFixed(2)}&lon=${c.lng.toFixed(2)}&r=${Math.round(Math.min(250, Math.max(10, km)))}`; }
        return l.src;
    }
