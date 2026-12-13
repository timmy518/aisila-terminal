    def('resample', '주기변환', C2, "주기를 바꾼다: 'W' 주, 'M' 월, 'Q' 분기, 'A' 연. 방법: 'last' 마지막, 'mean' 평균, 'sum' 합, 'first', 'max', 'min'", ['s:자료', 't:주기=M', 't:방법=last'], 'series', (s, to, how) => resample(s, String(to).toUpperCase(), how));
    def('yoy', '전년비', C2, '1년 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 365));
    def('qoq', '전분기비', C2, '3개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 91));
    def('mom', '전월비', C2, '1개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 30));
