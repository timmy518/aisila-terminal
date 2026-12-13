"""조위 근거 자료 취합."""
from coastal.signals.kma import collect_kma
from coastal.signals.official import _official
from coastal.signals.usgs import collect_usgs
from coastal.signals.warnings import collect_warnings

def _sources():
    """→ (지진 목록, 특보 목록, 공식 쓰나미 정보 이름 또는 '', 오류들)"""
    quakes, wx, official, errs = [], [], "", []
    collect_usgs(quakes, errs)
    collect_kma(quakes, errs)
    collect_warnings(wx, errs)
    official = _official(errs)
    return quakes, wx, official, errs
