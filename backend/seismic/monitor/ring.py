# """지진파 지도 원 좌표."""
# import math

# def ring(lon, lat, km_r, n=72):
#     k = math.cos(math.radians(lat))
#     return [[round(lon + km_r / (111.32 * k) * math.sin(2 * math.pi * i / n), 4), round(lat + km_r / 111.32 * math.cos(2 * math.pi * i / n), 4)] for i in range(n + 1)]
