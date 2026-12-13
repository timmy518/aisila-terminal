"""대체 번역 서비스의 언어 묶음."""


def fallback_batches(engines, rest, split, lang_of):
    batches = []
    if engines[:1] == ["gemini"]:  # 제미나이는 언어를 섞어 보내도 된다: 40개씩 한 번에 (10-27 피드 언어가 40개를 넘어 언어별로 나누면 호출이 몇 배가 된다)
        batches = [(None, c) for c in split(rest)]
    for src in [] if batches else dict.fromkeys(lang_of.get(t, "en") for t in rest):
        part = [t for t in rest if lang_of.get(t, "en") == src]
        batches += [(src, c) for c in split(part)]
    return batches
