    const API = '/api/mkt/atlas/jp/quake/', QAPI = '/api/mkt/atlas/quake/', JMA = 'https://www.jma.go.jp/bosai/';
    const KAPI = '/api/mkt/atlas/kma/';  // 한국 기상청 지진해일 특보·정보 (kma.py — 대한민국 탭 알림 띠가 30초마다)
    const KMA_INFO_S = 6 * 3600, KMA_OFF_S = 30 * 60;  // 알림 띠에 둘 시간: 지진해일정보는 발표 뒤 6시간(동해 쪽 해일은 닿는 데 1시간 넘게 걸리고 몇 시간 이어진다) · 해제는 30분. 경보·주의보는 발효 중인 동안 늘
    const KMA_COLOR = { 3: '#ff2800', 2: '#faf500', 1: '#3fa9f5', 0: '#888888' };  // 경보 · 주의보 · 정보 · 해제 (지도 레이어와 같은 색)
    const EMPTY = { type: 'FeatureCollection', features: [] };
