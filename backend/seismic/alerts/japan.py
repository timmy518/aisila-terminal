"""일본 지진과 쓰나미 알림 결합."""
from seismic.alerts.jma_quakes import append_quakes
from seismic.alerts.jma_tsunami import append_tsunami
# from seismic.monitor.alerts import append_early

def jp_items(now):
    out = []
    # append_early(out, now)
    append_quakes(out, now)
    append_tsunami(out, now)
    return out
