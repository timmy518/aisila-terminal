
    // ---------------------------------------------------------------- 식 읽기
    const RE_TOKEN = /\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|'([^']*)'|"([^"]*)"|([A-Za-z_À-￿][\wÀ-￿]*)|(<=|>=|==|!=|&&|\|\||[-+*\/^%(),<>=!]))/y;
    function tokenize(text) {
        const out = [];
        RE_TOKEN.lastIndex = 0;
        while (RE_TOKEN.lastIndex < text.length) {
            const at = RE_TOKEN.lastIndex, m = RE_TOKEN.exec(text);
            if (!m) { if (!text.slice(at).trim()) break; throw new Error(`식을 읽을 수 없습니다: "${text.slice(at, at + 12).trim()}" 부근`); }
            if (m[1] != null) out.push({ k: 'num', v: Number(m[1]) });
            else if (m[2] != null || m[3] != null) out.push({ k: 'str', v: m[2] != null ? m[2] : m[3] });
            else if (m[4] != null) out.push({ k: 'id', v: m[4] });
            else out.push({ k: 'op', v: m[5] });
        }
        return out;
    }
