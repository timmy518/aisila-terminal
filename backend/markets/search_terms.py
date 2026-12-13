"""뉴스와 소셜 검색어 분리."""


def search_terms(query, limit):
    return [word.strip().lower() for word in query.split("|") if len(word.strip()) >= 2][:limit]
