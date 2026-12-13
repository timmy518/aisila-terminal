    def('if', '조건', C2, '조건이 참(0이 아님)이면 앞의 값, 아니면 뒤의 값', ['s:조건', 's:참일때', 's:거짓일때'], 'series', null);  // 계산은 아래 call()에서 따로 한다
    def('high', '고가', C2, '봉 자료의 고가', ['s:자료'], 'series', (s) => mk(s.t, (s.h || s.v).slice(), s));
    def('low', '저가', C2, '봉 자료의 저가', ['s:자료'], 'series', (s) => mk(s.t, (s.l || s.v).slice(), s));
    def('open', '시가', C2, '봉 자료의 시가', ['s:자료'], 'series', (s) => mk(s.t, (s.o || s.v).slice(), s));

