
    // ---------------------------------------------------------------- 매크로 페이지: 종합 진단, 경제지표, 금리, 침체 신호, 공포·탐욕

    let macro = null, scorePeriod = store.get('scorePeriod', 'd1'), fomcPick = 0, fomcMode = store.get('fomcMode', 'range');
    const SCORE_LABEL = ['', '약세', '약세', '중립', '강세', '강세'], SCORE_CLASS = ['', 'down', 'down', 'flat', 'up', 'up'];
    const FG_KO = { 'extreme fear': '극단적 공포', 'fear': '공포', 'neutral': '중립', 'greed': '탐욕', 'extreme greed': '극단적 탐욕' };
    const TREND_LABEL = { tech: 'QQQ ÷ SPXT', consumer: 'XLY ÷ XLP', credit: 'HYG ÷ IEF', global: 'SPY ÷ EFA' };
    const noData = '<div class="empty">데이터를 받지 못했습니다</div>';
    // FRED가 막혔을 때(점검 등, 2026-10-22): 칸 제목 옆에 까닭과 '○/○ ○○:○○에 받아 둔 값'을 · 값이 아예 없으면 빈 칸에 까닭을 (서버 macro.stale)
    const staleText = (key) => {
        const s = macro && macro.stale && macro.stale[key]; if (!s) return '';
        const d = s.saved ? new Date(s.saved * 1000) : null, hm = d ? `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}` : '';
        return s.error + (hm ? ` · ${hm}에 받아 둔 값` : '');
    };
    const staleSub = (id, base, key) => { const t = staleText(key); $(id).innerHTML = esc(base) + (t ? ` · <span style="color:var(--text-accent)">${esc(t)}</span>` : ''); };
    const noDataWhy = (key) => { const t = staleText(key); return t ? `<div class="empty">데이터를 받지 못했습니다 · ${esc(t)}</div>` : noData; };
    const monthDay = (iso) => `${Number(iso.slice(5, 7))}/${Number(iso.slice(8, 10))}`;
