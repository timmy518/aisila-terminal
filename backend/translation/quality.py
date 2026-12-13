"""제미나이 응답의 문자와 숫자 검사."""
from translation.claude import claude_tr
from translation.engines import TR


def check_translation(name, good, lang_of):
    if name == "gemini" and claude_tr:  # 10-28: 제미나이 번역도 글자 검사(한글 없음·원문 그대로·외국 글자 남음) → 걸리면 Apps Script 로. 숫자는 세기만 (더 나은 엔진이 없어서 그대로 쓴다)
        for t in list(good):
            if not claude_tr.ok(t, good[t], False):
                claude_tr.note("제미나이→Apps Script", t, good.pop(t), "글자 검사")
            elif not claude_tr.nums_ok(t, good[t], lang_of.get(t)):
                TR["gemini_num_off"] = TR.get("gemini_num_off", 0) + 1
                claude_tr.note("제미나이 숫자 안 맞음(그대로 씀)", t, good[t], claude_tr.nums_why(t, good[t], lang_of.get(t)))
