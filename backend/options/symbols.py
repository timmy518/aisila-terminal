"""옵션 기초 종목과 계약 기호."""
from options.catalog import OPT_ROOTS


def contract_roots(sym):
    code = sym.replace("-", "").replace(".", "").lstrip("^")
    roots = OPT_ROOTS.get(code, (code,))
    return code, roots
