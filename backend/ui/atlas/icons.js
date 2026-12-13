
    // 아이콘: 흰색 모양을 만들어 두고 지도에서 색을 입힌다 (위쪽이 진행 방향)
    // 색 네모 + 글자 표지 그림: 이름이 'bdg|글자|색[|w]' 인 그림을 지도가 찾으면 그 자리에서 그려 넣는다 (w = 흰 테두리).
    // 레이어의 badge 설정과 지진 창(atlas_quake.js)의 관측점 진도가 같이 쓴다 (2026-10-27 사용자: 동그라미 대신 색깔과 숫자로)
    function badgeImage(e) {
        const name = e && e.id; if (!name || !name.startsWith('bdg|') || map.hasImage(name)) return;
        const [, text, color, ring] = name.split('|'), k = 2, cv = document.createElement('canvas'), g = cv.getContext('2d');
        g.font = `bold ${11 * k}px sans-serif`;
        const w = Math.max(16, Math.ceil(g.measureText(text).width / k) + 8), h = 16;
        cv.width = w * k; cv.height = h * k;
        const rgb = (() => { const t = document.createElement('canvas').getContext('2d'); t.fillStyle = color || '#888'; const s = t.fillStyle; if (s[0] === '#') return [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)); return (s.match(/[\d.]+/g) || [136, 136, 136]).slice(0, 3).map(Number); })();
        const light = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 150;
        const r = 3 * k, x0 = k, y0 = k, x1 = cv.width - k, y1 = cv.height - k;
        g.beginPath(); g.moveTo(x0 + r, y0); g.arcTo(x1, y0, x1, y1, r); g.arcTo(x1, y1, x0, y1, r); g.arcTo(x0, y1, x0, y0, r); g.arcTo(x0, y0, x1, y0, r); g.closePath();
        g.fillStyle = color || '#888'; g.fill(); g.lineWidth = ring ? 2 * k : k; g.strokeStyle = ring ? '#ffffff' : 'rgba(0,0,0,.85)'; g.stroke();
        g.font = `bold ${11 * k}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = light ? '#000' : '#fff';
        g.fillText(text, cv.width / 2, cv.height / 2 + 0.5 * k);
        map.addImage(name, g.getImageData(0, 0, cv.width, cv.height), { pixelRatio: k });
    }
    function icons() {
        const shapes = {
            plane: (g) => { g.moveTo(32, 4); g.lineTo(37, 24); g.lineTo(60, 40); g.lineTo(60, 46); g.lineTo(37, 39); g.lineTo(36, 52); g.lineTo(44, 58); g.lineTo(44, 62); g.lineTo(32, 59); g.lineTo(20, 62); g.lineTo(20, 58); g.lineTo(28, 52); g.lineTo(27, 39); g.lineTo(4, 46); g.lineTo(4, 40); g.lineTo(27, 24); },
            ship: (g) => { g.moveTo(32, 4); g.lineTo(46, 26); g.lineTo(46, 58); g.lineTo(18, 58); g.lineTo(18, 26); },
            tri: (g) => { g.moveTo(32, 6); g.lineTo(58, 54); g.lineTo(6, 54); },
            arrow: (g) => { g.moveTo(32, 2); g.lineTo(48, 28); g.lineTo(37, 28); g.lineTo(37, 62); g.lineTo(27, 62); g.lineTo(27, 28); g.lineTo(16, 28); },
            sat: (g) => { g.rect(24, 24, 16, 16); g.rect(4, 27, 16, 10); g.rect(44, 27, 16, 10); },
            cam: (g) => { g.rect(8, 20, 34, 26); g.moveTo(44, 30); g.lineTo(58, 20); g.lineTo(58, 46); g.lineTo(44, 36); },
            star: (g) => { for (let i = 0; i < 10; i++) { const r = i % 2 ? 12 : 28, a = Math.PI * i / 5 - Math.PI / 2; g[i ? 'lineTo' : 'moveTo'](32 + r * Math.cos(a), 32 + r * Math.sin(a)); } }
        };
        Object.entries(shapes).forEach(([name, draw]) => {
            const c = document.createElement('canvas'); c.width = c.height = 64;
            const g = c.getContext('2d'); g.fillStyle = '#fff'; g.beginPath(); draw(g); g.closePath(); g.fill();
            map.addImage('at-' + name, g.getImageData(0, 0, 64, 64), { sdf: true, pixelRatio: 2 });
        });
    }
