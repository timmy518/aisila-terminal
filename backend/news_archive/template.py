# """기사 보관 문서 서식."""

# def esc(text): return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# PAGE = """<!DOCTYPE html>
# <html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
# <title>__TITLE__</title>
# <style>
# body { margin: 0; background: #f6f5f1; color: #1c1c1c; font: 17px/1.85 "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; }
# main { max-width: 720px; margin: 0 auto; padding: 36px 20px 60px; background: #fff; min-height: 100vh; box-sizing: border-box; }
# .meta { color: #666; font-size: 14px; } .meta b { color: #b3541e; font-weight: 600; }
# h1 { font-size: 28px; line-height: 1.4; margin: 6px 0 22px; }
# img { display: block; max-width: 100%; height: auto; margin: 0 0 24px; }
# p { margin: 0 0 1.05em; word-break: keep-all; overflow-wrap: anywhere; }
# footer { margin-top: 40px; padding-top: 14px; border-top: 1px solid #ddd; color: #777; font-size: 13px; line-height: 1.7; overflow-wrap: anywhere; } .note { color: #999; font-size: 13px; }
# </style></head><body><main>
# <div class="meta"><b>__SRC__</b> · __WHEN__</div>
# <h1>__TITLE__</h1>
# __PHOTO__
# __BODY__
# <footer>원문: <a href="__LINK__">__LINK__</a><br>저장: __SAVED__ · 본문 추린 방법: __HOW__</footer>
# </main></body></html>"""
