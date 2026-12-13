    function attach() {
        style();
        if (!attached) {
            attached = true;
            styleHook = () => { if (attached) { layers(); paintAll(); } };
            map.on('styledata', styleHook); map.on('load', styleHook);
            clickHook = (e) => { const f = e.features && e.features[0]; if (f && on) pickQuake(f.properties.eid, false); };
            map.on('click', 'jq-quakes', clickHook);
            map.on('mouseenter', 'jq-quakes', pointer); map.on('mouseleave', 'jq-quakes', unpointer);
//             ['mousedown', 'touchstart', 'wheel'].forEach((n) => map.on(n, touched));  // 지도를 직접 만진 때 (자동으로 따라가기를 멈춘다)
            layers();
//             if (!ptsAsked) { ptsAsked = true; fetch(API + 'points', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d && Array.isArray(d.points)) { pts = d.points; paintPts(); renderShake(); } else ptsAsked = false; }).catch(() => { ptsAsked = false; }); }
            jmaTimer = setInterval(() => { if (visible()) jma(); }, 30000);
            if (!on) jma();
        }
        // if (!timer) tick();
    }
    function detach() {
        attached = false; clearInterval(jmaTimer); jmaTimer = 0;
        if (map) {
            if (styleHook) { map.off('styledata', styleHook); map.off('load', styleHook); }
            if (clickHook) map.off('click', 'jq-quakes', clickHook);
            map.off('mouseenter', 'jq-quakes', pointer); map.off('mouseleave', 'jq-quakes', unpointer);
//             ['mousedown', 'touchstart', 'wheel'].forEach((n) => map.off(n, touched));
            OURS.slice().reverse().forEach((id) => { try { if (map.getLayer(id)) map.removeLayer(id); } catch (e) { /* 지도가 바뀌는 중 */ } });
            ['jq-quakes'].forEach((id) => { try { if (map.getSource(id)) map.removeSource(id); } catch (e) { /* 지도가 바뀌는 중 */ } });
        }
        hideToast(); hidePin();
        jmaSeen = null; tsuSeen = null;  // 다시 들어오면 그때의 기상청 목록을 바탕으로 삼는다 (밖에 있던 동안의 지진으로 옮기지 않게)
    }
    const pointer = () => { map.getCanvas().style.cursor = 'pointer'; }, unpointer = () => { map.getCanvas().style.cursor = ''; };
    const winShown = () => on && box && box.offsetParent !== null;
    const mapShown = () => !!(root && root.offsetParent !== null && map && map.getContainer().offsetParent !== null);
    const visible = () => attached && !document.hidden && (winShown() || (watching && mapShown()));
