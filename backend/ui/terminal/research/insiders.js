    function rsRenderInsider() {
        const d = rs.insider;
        if (!d) { $('rs-insider').innerHTML = rs.insiderErr ? noData : ''; return; }
        const c = d.counts, n = (k) => c[k] && c[k].m3 != null ? c[k].m3 : 0;
        $('rs-insider-sub').innerHTML = `최근 3개월 장내 <span class="up">매수 ${n('buys')}건</span> · <span class="down">매도 ${n('sells')}건</span>`;
        const role = (r) => /officer/i.test(r || '') ? '임원' : /director/i.test(r || '') ? '이사' : /owner|beneficial/i.test(r || '') ? '대주주' : esc(r || '');
        $('rs-insider').innerHTML = d.rows.map((r) => {
            const [label, cls] = RS_SIDE[r.side] || RS_SIDE.other;
            return `<div class="rs-row rs-insider" title="${esc(r.kind)}"><div>${esc(r.name)}<br><span class="tag ${cls}">${label}</span> <small>${role(r.role)} · ${r.date.replace(/-/g, '.')}</small></div>`
                + `<div class="r ${cls}">${r.value ? (r.side === 'sell' || r.side === 'dispose' ? '−' : '+') + '$' + big(r.value) : '–'}<br><small>${r.shares ? big(r.shares) + '주' : ''}${r.price ? ' @ ' + usd(r.price) : ''}</small></div></div>`;
        }).join('') || '<div class="empty">최근 내부자 거래가 없습니다</div>';
    }

