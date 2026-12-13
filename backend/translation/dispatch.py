"""뉴스·소셜 번역 순서."""
import re
import time
from concurrent.futures import ThreadPoolExecutor

import secret_vault
from markets.settings import settings
from news.service import NEWS, NEWS_ALL, NEWS_SCOPE
from social.service import SOCIAL
from translation.apps_script import _translate_gas, _translate_gas_mixed
from translation.batches import TR_PER_PASS, _tr_chunks
from translation.cache import _tr_cache, _tr_save
from translation.claude import claude_tr
from translation.engines import TR, _haiku_only, _tr_fail, _tr_ok, _tr_ready
from translation.gemini import GEMINI_MODELS, _translate_gemini
from translation.links import TR_LINK_KO, _link_only
from translation.prompts import TR_PROMPT, TR_PROMPT_SOCIAL

TR_CLAUDE_PAR = 2  # Claude(Haiku) 묶음은 2개씩 같이 부른다 (빨라서 밀리지 않게 — 10-27 밤 붐빌 때 최신 3,000건 밖으로 밀려난 기사 11~20%가 번역되지 않았다)
# Claude 가 답은 했는데 검사·거절로 못 쓴 제목 → 이만큼 Claude 를 건너뛰고 제미나이 → Apps Script 에만 (12-03: 받아 줄 엔진이 없으면 같은 제목이 회차마다 Haiku 로 다시 가 새 제목의 약 2.7배를 보냈다).
# 48시간 = 뉴스 하루치·소셜 48시간 창에 맞춤(그보다 오래된 제목은 번역 차례에 오지 않는다). 서버가 켜져 있는 동안만 (파일에 남기지 않는다)
TR_CLAUDE_NO_SEC = 48 * 3600
TR_CLAUDE_NO_MAX = 50000  # 기억 상한 — 넘으면 오래된 것부터 버린다 (제목 평균 약 200자 → 최대 약 25MB, 번역 캐시 상한 20만 개의 4분의 1)
TR_NOWORDS = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/\S*|@[\w.\-]+|#\w+", re.I)  # 링크·@아이디·#태그 (이것만 남는 글은 번역하지 않는다)


def _translate_pending(titles, limit=TR_PER_PASS):
    """번역 한 회차. 10-28 사용자 "소넷을 안쓰고 하이쿠단독에 어려운언어만 제미나이로":
    ① Claude(Haiku)가 맡을 제목(허용 언어·언어 모르는 제목)은 40개씩 2묶음을 같이 → 검사에 걸린 것은 ②로
    ② 나머지(어려운 언어·Haiku 가 못 한 것·Claude 가 쉬는 중이면 전부)는 제미나이(언어 섞어 40개씩) → 못 하면 Apps Script(언어별)
    12-03: claude_mode "haiku"(기본)에서는 ① 이 전부 받고 claude_tr 안에서 허용 밖 언어·Haiku 검사 실패를 Sonnet 이 맡는다(옛 방식은 "haiku_gemini").
    Claude 가 답은 했는데 검사·거절로 못 한 제목은 TR["claude_no"] 에 적어 48시간 ① 을 건너뛴다"""
    try:
        conf, cache, new = settings(), _tr_cache(), {}
        call = {"gemini": lambda batch, src, prompt: _translate_gemini(batch, secret_vault.get_secret("gemini_api_key"), conf.get("gemini_model") or GEMINI_MODELS[0], prompt),
                "apps-script": lambda batch, src, prompt: _translate_gas(batch, secret_vault.get_secret("translate_gas_url"), src) if src else _translate_gas_mixed(batch, secret_vault.get_secret("translate_gas_url"), lang_of)}
        now, giveup = time.time(), TR.setdefault("giveup", {})
        only = _haiku_only(conf)
        no = TR.setdefault("claude_no", {})
        for t in [t for t, at in no.items() if at <= now - TR_CLAUDE_NO_SEC]: del no[t]
        todo = [t for t in dict.fromkeys(titles) if t not in cache and giveup.get(t, 0) <= now
                and not (only and t in no)][:limit]
        for t in todo:  # 번역할 낱말이 없는 글은 엔진에 보내지 않는다 (엔진마다 검사에 걸려 돈만 쓰고 매 회차 다시 부르는 일이 없게)
            letters = re.findall(r"[^\W\d_]", TR_NOWORDS.sub(" ", t))
            if _link_only(t): new[t] = TR_LINK_KO  # 링크만 올린 글 → '(링크)' (10-28 사용자)
            elif not letters: new[t] = t  # 이모지·숫자·@·#뿐
            elif all("가" <= c <= "힣" or "ㄱ" <= c <= "ㅣ" for c in letters): new[t] = t  # 이미 한국어 ('(사진·영상)' 등)
        todo = [t for t in todo if t not in new]
        # 원문 언어 (뉴스 목록에 없는 제목 — 종목 뉴스 등 — 은 영어로 본다). 캐시를 다시 읽지 않게 이미 모아 둔 목록만 본다
        soc = SOCIAL  # 소셜 글(10-27)도 언어를 알아야 Apps Script가 원문 언어를 맞게 받는다
        lang_of = {i["title"]: i["lang"] for i in list(NEWS_ALL["items"] or NEWS.data or []) + list(soc.data or [])}
        market_titles = {i["title"] for i in (NEWS.data or []) if i.get("id") in NEWS_SCOPE["core"]}  # 시장 탭 기사 (claude_mode "mixed" 일 때만 Sonnet 으로)
        # 소셜 글은 뉴스 제목과 따로 묶고 전문 번역 지시문으로 (10-28 소셜 창 확인: 제목용 지시문이 여러 문장 글을 한 줄로 줄여 숫자가 빠지고, 같은 묶음의 멀쩡한 뉴스까지 통째로 제미나이로 갔다)
        social = {i["title"] for i in (soc.data or [])}
        prompt_of = lambda chunk: TR_PROMPT_SOCIAL if chunk[0] in social else TR_PROMPT
        split = lambda ts: _tr_chunks([t for t in ts if t not in social]) + _tr_chunks([t for t in ts if t in social])
        rest = list(todo)
        # ① Claude
        if _tr_ready(conf)[:1] == ["claude"]:
            mine, rest = claude_tr.route([t for t in todo if t not in no], conf, lang_of)
            rest += [t for t in todo if t in no]  # 전에 Claude 가 못 한 제목은 처음부터 제미나이 → Apps Script
            chunks = split(mine)

            def one(chunk):
                fails = set()  # Claude 가 답은 했는데 못 쓴 자리 (호출 오류·상한·쉬는 중은 넣지 않는다 — 다음 회차에 다시 Claude 로)
                if TR["skip"].get("claude", 0) > time.time(): return chunk, None, None, fails  # 앞 묶음에서 쉬기 시작했으면 부르지 않는다
                try: return chunk, claude_tr.translate(chunk, conf, lang_of, market_titles, prompt_of(chunk), fails=fails), None, fails
                except Exception as e: return chunk, None, e, set()
            with ThreadPoolExecutor(max_workers=TR_CLAUDE_PAR) as pool:
                for chunk, out, err, fails in pool.map(one, chunks):
                    if err is not None: _tr_fail("claude", err)
                    if not isinstance(out, list) or len(out) != len(chunk):
                        rest += chunk  # 통째로 다음 엔진으로
                        continue
                    for i in fails:
                        if out[i] is None: no[chunk[i]] = time.time()
                    good = {t: str(x).strip() for t, x in zip(chunk, out) if x is not None and str(x).strip()}
                    if good: new.update(good); cache.update(good); _tr_ok("claude", len(good))  # 바로 캐시에 (화면이 회차 끝을 기다리지 않게)
                    rest += [t for t in chunk if t not in good]  # 검사에 걸린 것·허용 언어 밖은 다음 엔진으로
            if len(no) > TR_CLAUDE_NO_MAX:
                for t in sorted(no, key=no.get)[:len(no) - TR_CLAUDE_NO_MAX]: del no[t]
        # ② 제미나이 → Apps Script. 전용 모드의 미번역 제목은 원문으로 남긴다.
        if only:
            rest = []
        engines = [n for n in _tr_ready(conf) if n != "claude"]
        batches = []
        if engines[:1] == ["gemini"]:  # 제미나이는 언어를 섞어 보내도 된다: 40개씩 한 번에 (10-27 피드 언어가 40개를 넘어 언어별로 나누면 호출이 몇 배가 된다)
            batches = [(None, c) for c in split(rest)]
        for src in [] if batches else dict.fromkeys(lang_of.get(t, "en") for t in rest):
            part = [t for t in rest if lang_of.get(t, "en") == src]
            batches += [(src, c) for c in split(part)]
        for i, (src, batch) in enumerate(batches):
            if i: time.sleep(1)  # 호출 사이를 조금 띄운다 (10-28 4초→1초: 제미나이는 유료 등급 — 4초는 무료 등급의 분당 한도용이었고 소셜까지 상시 번역하니 밀렸다)
            done, pending = False, list(batch)
            for name in [n for n in _tr_ready(conf) if n != "claude"]:
                try:
                    out = call[name](pending, src, prompt_of(pending))
                    if not isinstance(out, list) or len(out) != len(pending): raise RuntimeError("번역 개수가 원문과 다름")
                    good = {t: str(x).strip() for t, x in zip(pending, out) if x is not None and str(x).strip()}
                    if name == "gemini" and claude_tr:  # 10-28: 제미나이 번역도 글자 검사(한글 없음·원문 그대로·외국 글자 남음) → 걸리면 Apps Script 로. 숫자는 세기만 (더 나은 엔진이 없어서 그대로 쓴다)
                        for t in list(good):
                            if not claude_tr.ok(t, good[t], False):
                                claude_tr.note("제미나이→Apps Script", t, good.pop(t), "글자 검사")
                            elif not claude_tr.nums_ok(t, good[t], lang_of.get(t)):
                                TR["gemini_num_off"] = TR.get("gemini_num_off", 0) + 1
                                claude_tr.note("제미나이 숫자 안 맞음(그대로 씀)", t, good[t], claude_tr.nums_why(t, good[t], lang_of.get(t)))
                    if good: new.update(good); cache.update(good); _tr_ok(name, len(good)); done = True
                    pending = [t for t in pending if t not in good]
                    if not pending: break
                except Exception as e:
                    _tr_fail(name, e)
            for t in pending: giveup[t] = time.time() + 3600  # 쓸 수 있는 엔진을 다 거쳐도 안 된 제목은 한 시간 쉰다 (매 회차 같은 제목에 돈을 쓰지 않게)
            if not done: break
        if len(giveup) > 5000:
            for t in [t for t, until in giveup.items() if until <= now]: del giveup[t]
        if new:
            cache.update(new)
            _tr_save(new)
    except Exception as e:
        TR["errors"]["저장"] = type(e).__name__
    finally:
        TR["busy"] = False
