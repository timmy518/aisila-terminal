    // 쓰나미 칸: 기상청 발령(센 구역부터 · 색 네모 = 예상 최대 높이) · 해안 관측 · 먼바다 관측 · 먼바다 관측으로 어림한 해안 높이 · DART 부표 이상 감지
    const hm = (s) => (s ? new Date(s * 1000).toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }) : '');
    const tsuTag = (a) => `<span class="jq-si" style="background:${a.color};color:${a.lvl >= 3 ? '#fff' : '#000'}">${h(a.height || '–')}</span>`;
    function tsuCounts(areas) {
        const n = {}; areas.forEach((a) => { const k = a.kind.split(' (')[0]; n[k] = (n[k] || 0) + 1; });
        return Object.entries(n).map(([k, v]) => `${k} ${v}`).join(' · ') + '구역';
    }
