"""일본 기상청 진원 위치와 깊이."""
import re

def where(cod):  # '+32.4+130.6-10000/' → (위도, 경도, 깊이 km)
    m = re.match(r"^([+-][\d.]+)([+-][\d.]+)(?:([+-]\d+))?/", cod or "")
    return (float(m.group(1)), float(m.group(2)), abs(int(m.group(3))) / 1000 if m.group(3) else None) if m else None
