"""장중·일별 시세 종목 연결."""

# 지역별: rows (출처의 이름표, 이름, 소수 자리, 시장, 60일 흐름을 그릴 Yahoo 종목) · static (장중 값의 출처가 없어 Yahoo 일별 종가로 두는 줄) · vol (실현 변동성을 셈할 지수)
# · perf (자산 성적의 Yahoo 종목 → 출처의 이름표) · sectors (업종 ETF의 Yahoo 종목 → 출처의 이름표). 이름표가 (종목, 거래소)면 구글, 글이면 서버의 Yahoo 시세(환율)
G_LIVE = {
    "jp": {"rows": [(("NI225", "INDEXNIKKEI"), "닛케이 225", 2, "jp", "^N225"), (("TOPIX", "INDEXTOPIX"), "TOPIX", 2, "jp", "1306.T"), ("JPY=X", "엔/달러", 2, "fx", "JPY=X")], "static": [], "vol": ("^N225", "닛케이 225"),
           "perf": {"^N225": ("NI225", "INDEXNIKKEI"), "1306.T": ("1306", "TYO"), "JPY=X": "JPY=X", "7203.T": ("7203", "TYO"), "6758.T": ("6758", "TYO"), "8306.T": ("8306", "TYO"), "9984.T": ("9984", "TYO"), "8035.T": ("8035", "TYO")},
           "sectors": {f"{n}.T": (str(n), "TYO") for n in range(1617, 1634)}},
    "cn": {"rows": [(("000001", "SHA"), "상하이종합", 2, "cn", "000001.SS"), (("000300", "SHA"), "CSI 300", 2, "cn", "510300.SS"), (("399001", "SHE"), "선전성분", 2, "cn", "399001.SZ"), (("399006", "SHE"), "창업판 (차이넥스트)", 2, "cn", None),
                    (("HSI", "INDEXHANGSENG"), "항셍", 2, "hk", "^HSI"), ("CNH=X", "위안/달러 (역외 CNH)", 4, "fx", "CNH=X")], "static": [("3033.HK", "항셍테크 (ETF)", 3), ("^VXFXI", "변동성 지수 (VXFXI)", 2)], "vol": None,
           "perf": {"000001.SS": ("000001", "SHA"), "^HSI": ("HSI", "INDEXHANGSENG"), "3033.HK": ("3033", "HKG"), "0700.HK": ("0700", "HKG"), "9988.HK": ("9988", "HKG"), "600519.SS": ("600519", "SHA"), "300750.SZ": ("300750", "SHE")},
           "sectors": {}},
    "eu": {"rows": [(("SXXP", "INDEXSTOXX"), "STOXX 유럽 600", 2, "eu", "^STOXX"), (("SX5E", "INDEXSTOXX"), "유로스톡스 50", 2, "eu", "^STOXX50E"), (("DAX", "INDEXDB"), "독일 DAX", 2, "eu", "^GDAXI"), (("PX1", "INDEXEURO"), "프랑스 CAC 40", 2, "eu", "^FCHI"),
                    (("UKX", "INDEXFTSE"), "영국 FTSE 100", 2, "uk", "^FTSE"), ("EURUSD=X", "달러/유로", 4, "fx", "EURUSD=X")], "static": [], "vol": ("^STOXX50E", "유로스톡스 50"),
           "perf": {"^STOXX": ("SXXP", "INDEXSTOXX"), "^STOXX50E": ("SX5E", "INDEXSTOXX"), "^GDAXI": ("DAX", "INDEXDB"), "^FCHI": ("PX1", "INDEXEURO"), "^FTSE": ("UKX", "INDEXFTSE"), "EURUSD=X": "EURUSD=X",
                    "ASML.AS": ("ASML", "AMS"), "SAP.DE": ("SAP", "ETR"), "MC.PA": ("MC", "EPA"), "NOVO-B.CO": ("NOVO-B", "CPH")},
           "sectors": {}},
}
