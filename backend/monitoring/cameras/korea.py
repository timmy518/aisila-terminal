"""국내 교통 카메라 자료."""
from monitoring.bounds import bbox
from monitoring.cache import cached
from monitoring.config import conf
from monitoring.records import table
from monitoring.traffic.national import its

def live_cams_kr(q):
    """한국 고속도로·국도 CCTV (국가교통정보센터). 열쇠(its_kr_key)가 있어야 하고, 보고 있는 범위만 받는다. 영상 주소는 잠깐만 살아 있다."""
    key, box = conf("its_kr_key"), bbox(q)
    if not key: return table(["lon", "lat", "name", "kind", "url", "src", "iso"], [], need="its_kr_key")
    if not box: return table(["lon", "lat", "name", "kind", "url", "src", "iso"], [])
    box = [round(max(124.0, box[0]), 1), round(max(33.0, box[1]), 1), round(min(132.0, box[2]), 1), round(min(39.0, box[3]), 1)]
    if box[0] >= box[2] or box[1] >= box[3]: return table(["lon", "lat", "name", "kind", "url", "src", "iso"], [])
    def make():
        rows = []
        for road, label in (("ex", "고속도로"), ("its", "국도")):
            body = its("cctvInfo", key, use=q.get("_by") or "map", type=road, cctvType="4", minX=box[0], maxX=box[2], minY=box[1], maxY=box[3]).json()
            data = (body.get("response") or {}).get("data") or []
            for c in data if isinstance(data, list) else [data]:
                if c.get("coordx") and c.get("cctvurl"): rows.append([round(float(c["coordx"]), 4), round(float(c["coordy"]), 4), c.get("cctvname") or "", "hls", c["cctvurl"], f"국가교통정보센터 {label}", "KR"])
        return table(["lon", "lat", "name", "kind", "url", "src", "iso"], rows)
    return cached("cams_kr:" + ",".join(map(str, box)), 240, make)
