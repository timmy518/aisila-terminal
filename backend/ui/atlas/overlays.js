    function cells(rows) {  // GPS 교란 칸(H3 번호)을 여섯모 면으로
        const feats = [];
        rows.forEach(([cell, good, bad]) => { const ring = h3.cellToBoundary(cell, true); if (Math.max(...ring.map((p) => p[0])) - Math.min(...ring.map((p) => p[0])) > 180) return; feats.push({ type: 'Feature', properties: { ratio: bad / (good + bad), good, bad, name: `GPS 교란 의심 ${Math.round(100 * bad / (good + bad))}%` }, geometry: { type: 'Polygon', coordinates: [ring] } }); });
        return { type: 'FeatureCollection', features: feats };
    }
    function night() {  // 지금 밤인 쪽을 덮는 면
        const now = new Date(), day = (Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) - Date.UTC(now.getUTCFullYear(), 0, 0)) / 86400000, g = 2 * Math.PI / 365 * (day - 1 + (now.getUTCHours() - 12) / 24);
        const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g), eot = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
        const sunLon = -15 * (now.getUTCHours() + now.getUTCMinutes() / 60 + eot / 60 - 12), ring = [];
        for (let lon = -180; lon <= 180; lon += 2) ring.push([lon, Math.atan(-Math.cos((lon - sunLon) * Math.PI / 180) / Math.tan(dec)) * 180 / Math.PI]);
        const pole = dec > 0 ? -90 : 90; ring.push([180, pole], [-180, pole], ring[0]);
        return { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [ring] } }] };
    }
