    // 붙여 넣은 글을 자료로: 줄마다 '날짜 값' (쉼표·탭·공백·세미콜론으로 나뉨). 값의 쉼표(1,234)는 뺀다. 날짜순으로 정렬하고 같은 날짜는 뒤의 것
    function addPasted(text, name) {
        const rows = new Map(); let bad = 0;
        text.split(/\r?\n/).forEach((line) => {
            const parts = line.trim().split(/[\t;]+|,\s*|\s+/).filter(Boolean); if (parts.length < 2) return;
            let day; try { day = F.toDay(parts[0]); } catch (e) { bad++; return; }
            const v = Number(parts.slice(1).join('').replace(/,/g, '').replace(/%$/, '')); if (!isFinite(v)) { bad++; return; }
            rows.set(day, v);
        });
        if (!rows.size) { msg = bad ? '읽은 줄이 없습니다 — 날짜 뒤에 값을 두세요 (예: 2026-01-31,123.4)' : '붙여 넣은 내용이 없습니다'; return renderCatalog(); }
        const t = [...rows.keys()].sort((a, b) => a - b), s = { t, v: t.map((d) => rows.get(d)) };
        const key = 'paste:' + (name || `붙여넣기 ${ws.items.filter((it) => it.key && it.key.startsWith('paste:')).length + 1}`);
        if (ws.items.some((it) => it.key === key)) { msg = '같은 이름의 붙여 넣은 자료가 있습니다'; return renderCatalog(); }
        const it = { id: nextId(), var: nextVar(), kind: 'data', key, name: key.slice(6), show: true, type: 'line', pane: 1, axis: 'l', color: nextColor(), series: s };
        data.set(key, s); ws.items.push(it); place(it, s); msg = ''; el('lab-paste').value = ''; el('lab-paste-name').value = '';
        refresh();
    }


    // A local snapshot retains official frequency even when there is just one observation.
    function addPublicSeries(snap) {
        if (ws.items.some(it=>it.key===snap.key)) return;
        const {key,name,unit,freq,source}=snap;
        const t=snap.dates.map(date=>F.toDay(date)), v=snap.values.slice();
        if (v.length!==t.length || !v.some(Number.isFinite) || !Object.hasOwn(FREQ_ORDER,freq)
                || t.some((day,i)=>!Number.isFinite(day)||(i && day<=t[i-1]))) throw Error('series');
        const series={t,v,freq,unit,source};
        const it={id:nextId(),var:nextVar(),kind:'data',key,name,show:true,type:'line',pane:1,axis:'l',color:nextColor(),series};
        data.set(key,series);
        ws.items.push(it);
        place(it,{v:v.filter(Number.isFinite)});
        refresh();
    }
