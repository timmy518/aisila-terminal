"""범위와 복합 단위 해석."""
import re

from translation_numbers.patterns import CONJ, RANGE


def resolve_ranges(low, ents):
    for a, b in zip(ents, ents[1:]):
        gap = low[a[4]:b[3]]
        if not a[1] and b[1] and re.fullmatch(RANGE, gap):  # 범위 '$4-6B' · '4 to 6 billion': 앞 수에도 뒤 단위를 붙여 본다
            a[0] = a[0] + [v * b[5] for v in a[0]]
        elif a[1] and a[5] >= 1e3 and a[0] and b[0]:  # 이어 쓴 수 '271 هزار و 500' = 271,500 · '2 میلیون و 500 هزار' = 250만 · '271 bin 500'
            toks = gap.replace(".", " ").split()
            small = b[0][0] < a[5] and (b[1] or b[0][0] < 1000)
            if small and toks and toks[0] == a[6] and (len(toks) == 1 or (len(toks) == 2 and toks[1] in CONJ)):
                a[0] = [x + y for x in a[0] for y in b[0]] + a[0]
                b[0] = []
    return [(e[0], e[1], e[2]) for e in ents if e[0]]
