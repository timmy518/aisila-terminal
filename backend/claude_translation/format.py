"""번역 응답 형식과 추가 지시."""

HAIKU_EXTRA = (" Write every person, team, place and organization name in Hangul the way Korean media do (e.g. Emmanuel Macron=에마뉘엘 마크롱, "
               "Real Madrid=레알 마드리드, Bundesliga=분데스리가); keep in Latin letters only tickers and acronyms Korean media also leave in English (e.g. NATO, EU, AI). "
               "Never leave Chinese characters, kana, Cyrillic, Arabic, Hebrew or other non-Korean script in the output. "
               "If you are unsure how a name is written in Korean, transliterate it by sound - never replace it with a different name. "
               "Translate every item; do not return any item untranslated. "
               "Return exactly one translation per input item, in the same order - never merge, split, skip or reorder items, and never add notes or corrections."
               " Convert large numbers into Korean units exactly, keeping the value: thousand=천, million=100만, billion=10억, trillion=1조 "
               "(e.g. $3.2 billion=32억 달러, €450 billion=4,500억 유로, 2.5 trillion yen=2조5천억 엔, 640 million=6억4천만). "
               "In many European and other languages miliard/mld/Mrd/milyar/milliárd/miliar means billion (10억) and bilion/billió/biljon/Billion(de) means trillion (1조). "
               "Keep multipliers, percentages and counts exactly as written (a 15-fold rise stays 15배). "
               "Do not add anything the headline does not say - no country names, outlets, reasons or context of your own. "
               "Translate common nouns, job titles and ordinary words as words, not as names (e.g. German Bauer=농민, French maire=시장, Spanish juez=판사); "
               "transliterate only real proper names. When a word has several meanings, choose the one that fits a news headline.")
SCHEMA = {"type": "object", "properties": {"translations": {"type": "array", "items": {"type": "string"}}}, "required": ["translations"], "additionalProperties": False}
