"""번역 응답에서 유효한 제목 선별."""


def translated_titles(chunk, out):
    good = {t: str(x).strip() for t, x in zip(chunk, out) if x is not None and str(x).strip()}
    return good
