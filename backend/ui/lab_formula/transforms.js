    def('resample', '주기변환', C2, "주기를 바꾼다: 'W' 주, 'M' 월, 'Q' 분기, 'A' 연. 방법: 'last' 마지막, 'mean' 평균, 'sum' 합, 'first', 'max', 'min'", ['s:자료', 't:주기=M', 't:방법=last'], 'series', (s, to, how) => resample(s, String(to).toUpperCase(), how));
    def('yoy', '전년비', C2, '1년 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 365));
    def('qoq', '전분기비', C2, '3개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 91));
    def('mom', '전월비', C2, '1개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 30));
    def('if', '조건', C2, '조건이 참(0이 아님)이면 앞의 값, 아니면 뒤의 값', ['s:조건', 's:참일때', 's:거짓일때'], 'series', null);  // 계산은 아래 call()에서 따로 한다
    def('high', '고가', C2, '봉 자료의 고가', ['s:자료'], 'series', (s) => mk(s.t, (s.h || s.v).slice(), s));
    def('low', '저가', C2, '봉 자료의 저가', ['s:자료'], 'series', (s) => mk(s.t, (s.l || s.v).slice(), s));
    def('open', '시가', C2, '봉 자료의 시가', ['s:자료'], 'series', (s) => mk(s.t, (s.o || s.v).slice(), s));

