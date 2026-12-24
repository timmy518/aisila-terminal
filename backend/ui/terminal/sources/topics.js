// Topic signals stay in this page. Never forward headlines, tickers or search terms.
const topicRules = [
    [/산불|열점|wildfire|forest fire|FIRMS/i, ['C60-15','D096','C60-23','C60-34']],
    [/기상|태풍|풍속|폭우|한파|폭염|강수|기온|바람|weather|windy|typhoon|hurricane|temperature/i, ['C60-23','C60-35','C12-02','C12-01']],
    [/지진|재난|지진해일|tsunami|earthquake/i,['C60-33','C61-01','D096']],
    [/해운|항만|항구|선박|운임|물류|해상|shipping|maritime|freight/i,['C48-01','C48-02','C48-19','C60-35']],
    [/공항|항공|여객기|항로|airport|airline/i,['C47-04','C47-05','C47-08']],
    [/관보|법령|입법|개정안|gazette|regulat/i,['C76-03','C76-13','C74-05']],
    [/제재|수출.?규제|sanction/i,['C51-13','D104','C76-03']],
    [/기업|인수|합병|실적|공시|자사주|법인|company|corporat|earnings|merger/i,['D104','D090','C68-07','C67-09']],
    [/물가|금리|고용|통계|통화|inflation|employment|GDP|CPI/i,['C76-02','C51-05','C51-12']],
    [/수입|무역|수출|관세|trade|tariff/i,['C76-05','C76-02','C76-03']],
    [/석유|에너지|발전|전력|electricity|energy/i,['C60-29','C60-30','C51-05']],
    [/비영리|보조금|지원금|조달|grants|nonprofit/i,['C75-09','D117','D119']],
    [/비트코인|이더리움|가상자산|bitcoin|ethereum/i,['C62-02','C62-03','D185']],
    [/공식.?발표|영상|브리핑|briefing|youtube/i,['C26-06','D029','C42-22']],
    [/논문|연구|논저|research|journal/i,['D116','C43-14','C04-52']],
    [/지도|지명|좌표|map|location/i,['C60-11','C61-01','D097']]
];
const entryPoints = {
    news:['C42-03','D029','C04-21','C42-22'],
    social:['D029','C26-06','C42-22','C04-21','D076'],
    research:['D104','C68-07','D090','C67-09','C51-13','C75-09'],
    atlas:['C60-11','C61-01','C60-15','C60-23','C60-35','C48-01','C48-02','C51-13'],
    lab:['C76-02','C51-05','C51-12','C51-02','D093']
};
function suggestions(origin, text) {
    const candidates = topicRules.filter(([pattern])=>pattern.test(text)).flatMap(([,ids])=>ids);
    return [...new Set([...candidates.slice(0,8),...entryPoints[origin]])];
}
