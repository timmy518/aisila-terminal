
    // ---------------------------------------------------------------- 공식 모음
    const FUNCS = [], BY_NAME = new Map();
    // def(영문 이름, 한글 이름, 분류, 설명, 입력들, 결과 종류, 계산)
    // 입력: 's:이름'(자료) 'n:이름=기본값'(숫자) 't:이름=기본값'(글자·날짜) 뒤에 ?를 붙이면 생략 가능, 's*:이름'은 자료 여러 개
    function def(id, ko, cat, desc, params, out, fn) {
        const ps = params.map((p) => { const m = p.match(/^(s\*|s|n|t):([^=?]+)(\?)?(?:=(.*))?$/); return { type: m[1], name: m[2], optional: !!m[3] || m[4] != null, def: m[4] == null ? undefined : m[1] === 'n' ? Number(m[4]) : m[4] }; });
        const f = { id, ko, cat, desc, params: ps, out, fn };
        FUNCS.push(f); BY_NAME.set(id, f); BY_NAME.set(ko, f);
    }
    const S = (f) => (s) => f(vals(s));  // 자료 하나 → 숫자

