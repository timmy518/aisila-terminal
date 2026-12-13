    const API = '/api/mkt/atlas/jp/quake/', QAPI = '/api/mkt/atlas/quake/', JMA = 'https://www.jma.go.jp/bosai/';
    const KAPI = '/api/mkt/atlas/kma/';  // 한국 기상청 지진해일 특보·정보 (kma.py — 대한민국 탭 알림 띠가 30초마다)
    const KMA_INFO_S = 6 * 3600, KMA_OFF_S = 30 * 60;  // 알림 띠에 둘 시간: 지진해일정보는 발표 뒤 6시간(동해 쪽 해일은 닿는 데 1시간 넘게 걸리고 몇 시간 이어진다) · 해제는 30분. 경보·주의보는 발효 중인 동안 늘
    const KMA_COLOR = { 3: '#ff2800', 2: '#faf500', 1: '#3fa9f5', 0: '#888888' };  // 경보 · 주의보 · 정보 · 해제 (지도 레이어와 같은 색)
    const EMPTY = { type: 'FeatureCollection', features: [] };
    const SHINDO = { 0: ['0', '#3d5466'], 1: ['1', '#6a8193'], 2: ['2', '#2f9fd8'], 3: ['3', '#2ebd7a'], 4: ['4', '#e2c43a'], '5-': ['5약', '#f5a623'], '5+': ['5강', '#ec7d12'], '6-': ['6약', '#e8473a'], '6+': ['6강', '#b8241b'], 7: ['7', '#9b3fb5'] };
    const RANK = ['1', '2', '3', '4', '5-', '5+', '6-', '6+', '7'];
    const TITLE = { 震度速報: '진도 속보', 震源に関する情報: '진원 정보', '震源・震度情報': '진원·진도 정보', 遠地地震に関する情報: '먼 곳의 지진 정보', 顕著な地震の震源要素更新のお知らせ: '진원 갱신', 長周期地震動に関する観測情報: '장주기 지진동 관측' };
    const PREF = ['', '홋카이도', '아오모리', '이와테', '미야기', '아키타', '야마가타', '후쿠시마', '이바라키', '도치기', '군마', '사이타마', '지바', '도쿄', '가나가와', '니가타', '도야마', '이시카와', '후쿠이', '야마나시', '나가노', '기후', '시즈오카', '아이치', '미에', '시가', '교토', '오사카', '효고', '나라', '와카야마', '돗토리', '시마네', '오카야마', '히로시마', '야마구치', '도쿠시마', '가가와', '에히메', '고치', '후쿠오카', '사가', '나가사키', '구마모토', '오이타', '미야자키', '가고시마', '오키나와'];
//     const VP = 6.0, VS = 3.5;  // km/초. P파·S파 원의 어림 속도 (얕은 지각의 평균쯤)
    const JAPAN = [120, 20, 156, 50];  // 기상청 새 지진 정보로 자동 확대하는 진원 범위 (서·남·동·북) — 먼 나라의 지진으로 일본 지도를 옮기지 않게
    const JMA_AFTER_ZOOM_S = 300;
    const h = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
//     const jst = (t) => Date.UTC(+t.slice(0, 4), +t.slice(4, 6) - 1, +t.slice(6, 8), +t.slice(8, 10) - 9, +t.slice(10, 12), +t.slice(12, 14));  // 'YYYYMMDDHHMMSS'(일본·한국 시각) → ms
//     const hhmmss = (t) => `${t.slice(8, 10)}:${t.slice(10, 12)}:${t.slice(12, 14)}`;
    const shindo = (v) => SHINDO[String(v || '').replace('弱', '-').replace('強', '+')] || null;
    const shindoText = (v) => { const s = shindo(v); return s ? s[0] : String(v || '').replace('弱', '약').replace('強', '강').replace('不明', '모름') || '–'; };
//     // 실시간 진도(계측 진도에 해당하는 값) → 기상청 진도 계급
//     const rtClass = (v) => (v == null ? null : v < 0.5 ? '0' : v < 1.5 ? '1' : v < 2.5 ? '2' : v < 3.5 ? '3' : v < 4.5 ? '4' : v < 5.0 ? '5-' : v < 5.5 ? '5+' : v < 6.0 ? '6-' : v < 6.5 ? '6+' : '7');
//     const rtBadge = (v) => { const s = SHINDO[rtClass(v)] || SHINDO[0]; return `<span class="jq-si" style="background:${s[1]}" title="실시간 진도 ${v.toFixed(1)}">${s[0]}</span>`; };
