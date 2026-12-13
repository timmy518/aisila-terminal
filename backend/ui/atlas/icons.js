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
