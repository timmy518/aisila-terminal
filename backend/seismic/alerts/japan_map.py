"""일본 지진과 국내 영향 레이어."""
import jp_quake
from monitoring.kr_quakes import kma_quakes
from seismic.alerts.foreign import attach_impact

def layer_jp_jma_kr(q):
    """레이어 '기상청 지진 정보 (일본)'에 한국 기상청 국외 지진 정보(국내 영향)를 'kr' 칸으로 붙인다"""
    body = jp_quake.layer_jma(q)
    try: krows, _ = kma_quakes()
    except Exception: krows = []
    cols, rows = attach_impact(body, krows)
    return dict(body, cols=cols, rows=rows)
