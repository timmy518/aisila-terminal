"""한글 종목명 목록 검색."""


def add_local_names(q, names, rows, seen, wide):
    for sym, ko in names.items():  # 미리 받아 둔 미국 종목의 한글 이름에서 찾는다
        if q in ko and sym not in seen:
            seen.add(sym); rows.append({"sym": sym, "name": "", "ko": ko, "exch": "", "type": ""})
            if len(rows) >= (14 if wide else 10): break
