"""번역을 기다리는 새 기사 표시."""
import time

from news.hold_state import TR_FIRST, TR_HOLD
from translation.batches import TR_BATCH


def visible_headlines(items, done, working):
    missing = {i["title"] for i in items if i["lang"] != "ko" and i["title"] not in done}
    # 다른 화면이 같은 대기 항목을 지워도 이번 응답을 계속 만든다.
    for title in TR_FIRST.copy():
        if title not in missing:
            TR_FIRST.pop(title, None)
    # 새로 들어온 영어 제목은 잠깐 붙잡았다가 번역된 채로 내보낸다 (영어로 떴다가 바뀌지 않게).
    # 밀린 게 많거나(서버를 막 켰을 때) 번역이 멈춰 있으면 붙잡지 않고 영어로 먼저 보여준다
    hold, now, out = working and len(missing) <= TR_BATCH, time.time(), []
    for i in items:
        title = i["title"]
        if i["lang"] == "ko": out.append(i)
        elif title in done: out.append({**i, "ko": done[title]})
        elif hold and now - TR_FIRST.setdefault(title, now) < TR_HOLD: continue
        else:
            TR_FIRST[title] = 0  # 한 번 영어로 내보낸 제목은 다시 붙잡지 않는다 (목록에서 사라졌다 나타나지 않게)
            out.append(i)
    return out, missing
