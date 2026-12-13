"""서울 교통 좌표 변환."""
import math

def tm_to_wgs84(x, y, lon0=127.0, lat0=38.0, k0=1.0, fe=200000.0, fn=500000.0):
    """GRS80 횡축 메르카토르(중부원점) 좌표 → 경위도. 서울 자료는 가산 북거(fn)가 50만(EPSG:5181)인 것과 60만(EPSG:5186)인 것이 섞여 있어 부르는 쪽에서 맞춘다"""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    def arc(phi): return a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi) + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi) - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    m = arc(math.radians(lat0)) + (y - fn) / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    phi1 = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu) + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu)
    n1 = a / math.sqrt(1 - e2 * math.sin(phi1) ** 2); t1 = math.tan(phi1) ** 2; c1 = ep2 * math.cos(phi1) ** 2
    r1 = a * (1 - e2) / (1 - e2 * math.sin(phi1) ** 2) ** 1.5
    d = (x - fe) / (n1 * k0)
    lat = phi1 - (n1 * math.tan(phi1) / r1) * (d ** 2 / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * ep2) * d ** 4 / 24 + (61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * ep2 - 3 * c1 ** 2) * d ** 6 / 720)
    lon = math.radians(lon0) + (d - (1 + 2 * t1 + c1) * d ** 3 / 6 + (5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * ep2 + 24 * t1 ** 2) * d ** 5 / 120) / math.cos(phi1)
    return math.degrees(lon), math.degrees(lat)


def seoul_point(x, y):
    """서울 돌발 정보의 TM 좌표를 경위도로. 북거 50만으로 풀어 서울 안(위도 37.3~37.8)이 아니면 60만으로 다시 푼다. 둘 다 아니면 None"""
    try: x, y = float(x), float(y)
    except (TypeError, ValueError): return None
    if x > 1000 and y > 1000:
        for fn in (500000.0, 600000.0):
            lon, lat = tm_to_wgs84(x, y, fn=fn)
            if 126.6 <= lon <= 127.3 and 37.3 <= lat <= 37.8: return round(lon, 5), round(lat, 5)
        return None
    return (round(x, 5), round(y, 5)) if 126.6 <= x <= 127.3 and 37.3 <= y <= 37.8 else None  # 이미 경위도로 오는 경우
