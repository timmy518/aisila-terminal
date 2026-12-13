
    // ---- 뉴스 묶기 (10-27 개선, 사용자 "묶기로직은 저렇게 개선시키고"): 같은 소식을 여러 매체·여러 언어가 쓴다. 6시간 안의 기사끼리
    //  ① 같은 언어끼리 원문 제목: 끝에 붙은 매체 이름(" - Reuters" 등)·여러 언어의 흔한 낱말을 빼고, 어미가 바뀌는 언어는 낱말 앞 5글자로 — 절반 넘게 겹치면 한 묶음
    //  ② 언어를 넘어 한국어 번역끼리: 번역(ko)의 두 글자 묶음(조사·흔한 말 빼고) — 절반 넘게 겹치면 한 묶음 (예: 같은 발롱도르 소식의 스페인어·아랍어·영어 기사)
    //  시험(10-27 하루치 1.2만 건): 접히는 외국어 기사 1.3% → 6.6%. 번역이 안 붙은 기사는 ①만
    const EN_STOP = new Set(['the', 'and', 'for', 'with', 'that', 'this', 'from', 'are', 'was', 'has', 'have', 'will', 'its', 'after', 'over', 'into', 'says', 'said', 'amid', 'not', 'but', 'you', 'your', 'his', 'her', 'their', 'what', 'how', 'why', 'who', 'new', 'more', 'than', 'about', 'out', 'off']);
    const NEWS_STOP = new Set([...EN_STOP, ...(`der die das und den dem des ein eine einer nicht mit von für auf ist sich bei aus nach wie auch noch nur über zum zur vor
        les des une pour dans par sur avec est qui que pas aux ses son plus selon los las del una por con para como sus más tras según ante sobre entre
        dos uma com mais pelo pela após dei degli delle per che non sul alla della nel dopo het een van voor met niet ook naar bij door als
        что как это его уже при после для від про його вже після się nie jak jest ale czy oraz przez bir ile için gibi daha olan çok kadar sonra önce
        yang dan dari untuk dengan ini itu tidak pada akan của và các cho với những được trong một là có không đã người din care pentru este după
        és az egy hogy nem meg már még csak után pro nebo jsou och att det som för med inte den har till efter`).split(/\s+/)]);
    const INFLECT = new Set(['ru', 'uk', 'pl', 'cs', 'sk', 'de', 'tr', 'hu', 'fi', 'ro', 'el', 'sr', 'hr', 'bg', 'lt', 'lv', 'et', 'pt', 'es', 'it', 'fr', 'nl', 'sv', 'id', 'ms']);
    const NEWS_TAIL = /\s+(?:[-–—|｜]\s+[^-–—|｜]{2,60}|[（(][^（）()]{2,30}[）)])\s*$/;
    const HEADTAG = /\[[^\]]{1,12}\]|\([^)]{1,12}\)|<[^>]{1,12}>|【[^】]{1,12}】/g;  // [속보], (종합), <단독> 같은 머리표
    function stripTail(n) {  // 끝에 붙은 매체 이름: 그 꼬리에 매체 이름(src)이 들어 있거나, 대문자·비라틴 글자로 시작하는 4낱말 이하일 때만 뺀다 ('– blev påkörd av buss' 같은 본문은 남긴다)
        const t = n.title.trim(), m = t.match(NEWS_TAIL);
        if (!m) return t;
        const tail = m[0].replace(/^[\s\-–—|｜（(]+|[\s）)]+$/g, ''), low = tail.toLowerCase(), src = String(n.src || '').toLowerCase();
        const isSrc = src && (low.includes(src.slice(0, 6)) || src.includes(low.slice(0, 6)));
        return isSrc || (tail.split(/\s+/).length <= 4 && !/^[a-zà-ÿ]/.test(tail)) ? t.slice(0, m.index).trim() : t;
    }
