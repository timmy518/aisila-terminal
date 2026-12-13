r"""커밋 전 개인정보·비밀값 검사 (2026-11-06 — 사용자 「나중에 공개가 될수도있다는것을 전제로 싹다 서칭해서 찾아내 / 모든부류의 개인정보를 전부」).

쓰는 법 (저장소 맨 위 폴더에서):
  python -I tools/privacy_check.py              커밋하려고 올려 둔 것(git add 한 것)만
  python -I tools/privacy_check.py --all        저장소에 들어갈 모든 파일 (.gitignore 밖 전부)
  python -I tools/privacy_check.py --msg 파일    커밋 메시지 초안 (메시지도 이력에 영구히 남는다)
걸린 것이 있으면 파일·줄·종류만 찍고 종료 코드 1. 값은 찍지 않는다(어디서 온 값인지와 길이만).

막는 것
  1) 실제 값 — 저장소 밖 파일에서만 읽는다(대소문자·한글 조합꼴은 맞춰서 찾음):
     backend/data/settings.json 의 열쇠·주소·연락처(+ nas_ddns 의 첫 마디) · backend/data/auth.json 의 비밀값·토큰·아이디·해시 · .env 의 값
     private_terms.txt (한 줄에 하나: 실명·NAS 주소·다른 개인 프로젝트 이름 같은 낱말)
  2) 꼴로 찾는 것: 내부망 IP · 메일 주소 · 휴대폰 번호 · 주민등록번호 꼴 · 열쇠처럼 보이는 값 · 주소 속 열쇠꼴 매개변수 · 개인 NAS/DDNS 주소 꼴
  3) 가린 위치 「표기」(「주행 지역」 등) 바로 둘레의 지명·고유 숫자 — 둘레 단서로 가린 값이 되살아나지 않게 (11-06 2차 점검)
  4) 올리면 안 되는 파일이 git 에 들어가 있는지 (.env · docker-compose.yaml · settings.json · auth.json 등)
공개해도 되는 것: 그 줄에 'privacy-ok' 를 적거나, tools/privacy_allow.txt 에 그 글자 그대로 한 줄.
"""
import json, os, re, subprocess, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET_KEY = re.compile(r"(?i)(key|secret|token|pass|pwd|url|contact|client_id|mail|user|account|webhook|chat|ddns|host)")
NEVER_TRACK = (".env", "docker-compose.yaml", "CLAUDE.local.md", "private_terms.txt", "backend/data/settings.json", "backend/data/auth.json",
               "backend/data/secrets.enc.json", "master.key", "aisila_master.key")
ALLOW_MAIL = re.compile(r"(?i)^(noreply@anthropic\.com|[^@]+@example\.(com|org|net)|[^@]+@users\.noreply\.github\.com)$")
PATTERNS = [
    ("내부망 IP", re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b")),
    ("메일 주소", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("휴대폰 번호", re.compile(r"(?<![\w.])01[016789][-. ]?\d{3,4}[-. ]?\d{4}(?!\d)")),
    ("주민등록번호 꼴", re.compile(r"(?<!\d)\d{6}-[1-8]\d{6}(?!\d)")),
    ("열쇠처럼 보이는 값", re.compile(r"(?i)(?:api[_-]?key|secret|token|passw(?:or)?d|serviceKey|appkey|client_secret)\s*[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_\-\.+/=%]{16,})[\"']")),
    # 주소 매개변수(?·&·; 바로 뒤)만 본다. 값은 16자 이상 + 글자·숫자 섞임이어야 해서 {KEY}·YOUR_API_KEY 같은 자리표시는 빠진다
    ("주소 속 열쇠꼴 매개변수", re.compile(r"(?i)[?&;](?:access|access[_-]?(?:key|token)|api[_-]?key|apikey|app[_-]?key|appid|auth(?:[_-]?(?:key|token))?|client[_-]?secret|consumer[_-]?(?:key|secret)|crtfc_key|key|private[_-]?key|secret|service[_-]?key|sig|signature|subscription[_-]?key|token|x[_-]api[_-]key)=(?=[A-Za-z0-9%._~+/=-]*\d)(?=[A-Za-z0-9%._~+/=-]*[A-Za-z])([A-Za-z0-9%._~+/=-]{16,})")),
    ("개인 NAS·DDNS 주소 꼴", re.compile(r"(?i)\b[a-z0-9][a-z0-9-]*\.(?:synology\.me|quickconnect\.to|diskstation\.me|myds\.me|i234\.me|dscloud\.(?:biz|me|mobi)|dsmynas\.(?:com|net|org)|familyds\.(?:com|net|org)|myqnapcloud\.com|duckdns\.org|iptime\.org|ddns\.net|no-ip\.org)\b")),
]
# 가린 위치 표기와, 그 둘레(앞뒤 40자)에 있으면 안 되는 지명·고유 숫자
PLACE_LABEL = re.compile("「(?:주행 지역|시험 길|시험 위치|표본 교차로)」")
PLACE_CLUE = re.compile(r"(?:[가-힣]{1,8}(?:IC|JC|나들목|분기점|톨게이트|요금소|고속도로|고속국도|국도|지방도|시청|군청|구청|교차로|사거리|삼거리)"  # '대로'는 '그대로' 같은 말이 걸려 뺌
                        r"|[가-힣]{2,8}(?:로|길)\s?(?:구간|단속)|\d{2,}\s?줄|\b(?:19|20)\d{2}-\d{2}\s?기준|[가-힣]{2,6}방향)")
NEAR = 40
SKIP_SUFFIX = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".woff", ".woff2", ".ttf", ".pdf", ".zip", ".gz", ".bin", ".mbtiles", ".pyc", ".dll", ".so")


def norm(s):
    return unicodedata.normalize("NFC", s).lower()


def load_private():
    """막을 실제 값 {값: 어디서 온 것} — 6글자 미만은 너무 흔해서 뺀다 (private_terms 는 2글자부터)"""
    vals = {}
    def add(v, where):
        if isinstance(v, str) and len(v.strip()) >= 6: vals[v.strip()] = where
    # 암호화 볼트(secrets.enc.json + 별도 마스터키)의 복호화 값도 메모리 안에서만 불러 비교한다
    try:
        backend_dir = os.path.join(ROOT, "backend")
        if backend_dir not in sys.path: sys.path.insert(0, backend_dir)
        import secret_vault
        for k, v in secret_vault.all_secret_values().items():
            add(v, "secrets.enc.json " + k)
            if k == "nas_ddns":
                head = str(v or "").strip().split(".")[0]
                if len(head) >= 4: vals[head] = "secrets.enc.json nas_ddns 첫 마디"
    except Exception: pass
    try:
        s = json.load(open(os.path.join(ROOT, "backend", "data", "settings.json"), encoding="utf-8"))
        for k, v in s.items():
            if SECRET_KEY.search(k): add(v, "settings.json " + k)
        head = str(s.get("nas_ddns") or "").strip().split(".")[0]
        if len(head) >= 4: vals[head] = "settings.json nas_ddns 첫 마디"
    except (OSError, ValueError): pass
    try:
        a = json.load(open(os.path.join(ROOT, "backend", "data", "auth.json"), encoding="utf-8"))
        add(a.get("secret"), "auth.json secret"); add(a.get("api_token"), "auth.json api_token")
        u = a.get("user") or {}
        for k in ("id", "hash", "salt", "ver"): add(u.get(k), "auth.json user." + k)
        for k, v in (a.get("mail") or {}).items(): add(v, "auth.json mail." + k)
    except (OSError, ValueError): pass
    try:
        for line in open(os.path.join(ROOT, ".env"), encoding="utf-8", errors="replace"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1); add(v.strip().strip("\"'"), ".env " + k.strip())
    except OSError: pass
    try:
        for i, line in enumerate(open(os.path.join(ROOT, "private_terms.txt"), encoding="utf-8"), 1):
            t = line.strip()
            if t and not t.startswith("#") and len(t) >= 2: vals[t] = f"private_terms.txt {i}번째 줄"
    except OSError: pass
    return {norm(v): w for v, w in vals.items()}


def load_allow():
    try: return {l.rstrip("\r\n") for l in open(os.path.join(ROOT, "tools", "privacy_allow.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")}
    except OSError: return set()


def git(*args):
    return subprocess.run(["git", "-c", "safe.directory=*", "-C", ROOT, *args], capture_output=True, check=True).stdout


def targets(mode, arg):
    if mode == "msg":
        return [(arg, lambda: open(arg, "rb").read())]
    if mode == "all":
        names = git("ls-files", "-co", "--exclude-standard", "-z").decode("utf-8", "replace").split("\0")
        return [(n, lambda n=n: open(os.path.join(ROOT, n), "rb").read()) for n in names if n]
    names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").decode("utf-8", "replace").split("\0")
    return [(n, lambda n=n: git("show", ":" + n)) for n in names if n]


def scan(name, text, private, allow):
    hits = 0
    lines = text.split("\n")
    low = norm(text)
    for value, where in private.items():
        start = 0
        while True:
            i = low.find(value, start)
            if i < 0: break
            print(f"  막음: {name}:{low.count(chr(10), 0, i) + 1} — 실제 값({where}, {len(value)}자)")
            hits += 1; start = i + len(value)
    for kind, rx in PATTERNS:
        for m in rx.finditer(text):
            v = m.group(1) if rx.groups else m.group(0)
            if v in allow or (kind == "메일 주소" and ALLOW_MAIL.match(v)): continue
            ln = text.count("\n", 0, m.start())
            if "privacy-ok" in lines[ln]: continue
            print(f"  확인: {name}:{ln + 1} — {kind} ({len(v)}자)")
            hits += 1
    for ln, line in enumerate(lines):
        if "privacy-ok" in line: continue
        for m in PLACE_LABEL.finditer(line):
            if PLACE_CLUE.search(line[max(0, m.start() - NEAR): m.end() + NEAR]):
                print(f"  확인: {name}:{ln + 1} — 가린 위치 {m.group(0)} 둘레에 지명·고유 숫자 (둘레 단서로 가린 값이 되살아남)")
                hits += 1
    return hits


def main():
    mode = "msg" if "--msg" in sys.argv else "all" if "--all" in sys.argv else "staged"
    arg = sys.argv[sys.argv.index("--msg") + 1] if mode == "msg" and len(sys.argv) > sys.argv.index("--msg") + 1 else None
    if mode == "msg" and not arg: sys.exit("쓰는 법: --msg <커밋 메시지 파일>")
    private, allow = load_private(), load_allow()
    if not private: print("  주의: 막을 실제 값을 하나도 못 읽었다 (settings.json·auth.json·.env·private_terms.txt 가 있는지)")
    hits = 0
    if mode != "msg":
        tracked = set(git("ls-files", "-z").decode("utf-8", "replace").split("\0"))
        for n in NEVER_TRACK:
            if n in tracked: print(f"  막음: {n} — 저장소에 들어가 있으면 안 되는 파일 (git rm --cached {n})"); hits += 1
        for n in tracked:
            if n.endswith(".key") or n.endswith("secrets.enc.json"):
                print(f"  막음: {n} — 마스터키·암호화 볼트 파일은 저장소에 넣을 수 없다 (git rm --cached {n})"); hits += 1
    for name, read in targets(mode, arg):
        if name.lower().endswith(SKIP_SUFFIX): continue
        try: raw = read()
        except (OSError, subprocess.CalledProcessError): continue
        if b"\0" in raw[:8192]: continue  # 이진 파일
        hits += scan(name, raw.decode("utf-8", "replace"), private, allow)
    print(("걸린 것 " + str(hits) + "개 — 고친 뒤 다시 돌리세요") if hits else "걸린 것 없음")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
