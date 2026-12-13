"""Claude 번역 사용 중지 확인."""
import os

from secret_vault import data_dir

DATA_DIR = data_dir()
USAGE_FILE = os.path.join(DATA_DIR, "claude_usage.json")
# 사용 중지 스위치 (2026-12-12 사용자 지시: 이 프로젝트의 Claude API 이용을 전부 중지 — 사용자가 다시 가동을 지시할 때까지).
#   data/claude_off.json 이 있으면 Claude API 를 한 번도 부르지 않는다: _ask·_check_cap 에서 막고, market.py 는 번역 엔진 목록에서 뺀다.
#   부를 때마다 파일이 있는지만 보므로 켜고 끄는 데 재시작이 필요 없다. 사용자가 다시 켜라고 지시하기 전에는 이 파일을 지우지 않는다.
STOP_FILE = os.path.join(DATA_DIR, "claude_off.json")


def stopped():
    """Claude 사용 중지 스위치가 켜져 있는지 (data/claude_off.json 이 있으면 중지)"""
    return os.path.exists(STOP_FILE)
