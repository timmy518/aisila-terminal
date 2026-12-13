
    // ---- TipRanks 애널리스트별 의견 (공식 API, 서버에 열쇠가 있을 때만). 무료 등급은 한 달 50회라 버튼을 눌렀을 때만 종목당 1회 부른다
    const trPick = (o, ...keys) => { for (const k of keys) if (o[k] != null && o[k] !== '') return o[k]; return null; };  // 항목 이름이 조금 달라도 읽히게 후보를 여럿 둔다
    const TR_ACTION = { initiated: '신규', assigned: '신규', resumed: '재개', upgraded: '상향', downgraded: '하향', reiterated: '유지', maintained: '유지' };
    function trUsage(u) {
        if (!u || typeof u !== 'object') return '';
        const find = (re) => { const k = Object.keys(u).find((key) => re.test(key) && typeof u[key] === 'number'); return k ? u[k] : null; };
        const left = find(/remain/i), limit = find(/limit/i), used = find(/used/i);
        return left != null ? `이번 달 ${left}회 남음` : limit != null && used != null ? `이번 달 ${Math.max(0, limit - used)}회 남음` : '';
    }
    function trBar() {
        if (rs.analyst && rs.analyst.source === 'tipranks') return `<div class="rs-src"><span>Data: TipRanks · 애널리스트별 최근 의견</span><span>최신순</span></div>`;
        if (!rs.tr || !rs.tr.enabled) return '';
        if (rs.trRows) return `<div class="rs-src"><span>Data by TipRanks · 애널리스트별 최근 의견</span><span>${rs.trTs ? ago(rs.trTs) + ' 받음' : ''}</span></div>`;
        const note = rs.trErr ? `<span class="down">${esc(rs.trErr)}</span>` : `<span>${trUsage(rs.tr.usage) || esc(rs.tr.error || '')}</span>`;
        return `<div class="rs-src"><button type="button" class="chip" data-tr="1"${rs.trBusy ? ' disabled' : ''} title="TipRanks 공식 API에서 이 종목의 애널리스트별 의견을 받습니다. 누를 때마다 호출 1회를 씁니다 (받은 뒤 하루 동안은 다시 쓰지 않음)">${rs.trBusy ? '받는 중...' : 'TipRanks 의견 받기'}</button>${note}</div>`;
    }
