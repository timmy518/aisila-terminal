"""기상청 응답 문자열 처리."""

def text_of(body):
    try: return body.decode("utf-8")
    except UnicodeDecodeError: return body.decode("cp949", "replace")


def data_lines(text): return [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]


def by_space(text): return [l.split() for l in data_lines(text)]


def by_comma(text):
    out = []
    for l in data_lines(text):
        cells = [c.strip() for c in l.split(",")]
        while cells and cells[-1] in ("", "="): cells.pop()
        if cells: out.append(cells)
    return out
