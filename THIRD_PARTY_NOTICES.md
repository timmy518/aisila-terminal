# Third-party notices

## KyoshinMonitorLib

The disabled color conversion code in backend/jp_quake.py derives from [KyoshinMonitorLib](https://github.com/ingen084/KyoshinMonitorLib/blob/master/LICENSE).

MIT License

Copyright (c) 2020 ingen084

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## 한국 기상청 API 목록

`backend/kma_catalog.json`의 API 목록과 요청·응답 명세는 [기상청 API허브](https://apihub.kma.go.kr/)에서 제공한 안내를 바탕으로 정리했습니다. [API허브 이용약관](https://apihub.kma.go.kr/policy.do)과 [기상청 저작권 정책](https://www.kma.go.kr/kma/guide/copyright.jsp)을 참고하세요. 실제 기상기후데이터를 공표하거나 제3자에게 제공할 때는 [출처 표시 안내](https://apihub.kma.go.kr/notice.do?seqNotice=57)를 따르세요.

## 일본 기상청 쓰나미 예보구역

`backend/atlas_data/jp_tsunami/areas.json`의 출처는 [일본 기상청(気象庁) 「津波予報区」](https://www.data.jma.go.jp/developer/gis.html)의 [2024년 5월 20일 공식 GIS 파일](https://www.data.jma.go.jp/developer/gis/20240520_AreaTsunami_GIS.zip)입니다. [일본 기상청 이용 조건](https://www.jma.go.jp/jma/kishou/info/coment.html)과 [공공데이터 이용규약 1.0](https://www.digital.go.jp/resources/open_data/public_data_license_v1.0)이 적용됩니다.

AISiLa Terminal에서 소속 미정 4건을 제외하고 66개 예보구역의 해안선을 연결·단순화했습니다. 작은 폐곡선을 생략하고 좌표를 소수 셋째 자리로 반올림한 뒤, 지도 표시용 표지 위치와 구역 범위를 계산해 JSON으로 변환했습니다.
