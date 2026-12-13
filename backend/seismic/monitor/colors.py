# """강진 영상의 색 눈금."""
# import colorsys

# # ColorConverter polynomial from KyoshinMonitorLib (MIT), Copyright (c) 2020 ingen084.

# def scale(r, g, b):
#     """색 → 0~1 눈금 (KyoshinMonitorLib ColorConverter.ConvertToScaleAtPolynomialInterpolation 과 같은 식). 실시간 진도 = 눈금 × 10 − 3"""
#     h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
#     if v <= 0.1 or s <= 0.75: return 0.0
#     if h > 0.1476: x = ((((((280.31 * h - 916.05) * h + 1142.6) * h - 709.95) * h + 234.65) * h - 40.27) * h) + 3.2217
#     elif h > 0.001: x = ((((151.4 * h - 49.32) * h + 6.753) * h - 2.481) * h) + 0.9033
#     else: x = ((-0.005171 * v - 0.3282) * v) + 1.2236
#     return max(0.0, x)
