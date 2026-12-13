"""일본 쓰나미 관측 연결 설정."""
import requests

HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"})
TSU_LIST = "https://www.jma.go.jp/bosai/tsunami/data/list.json"
TSU_DATA = "https://www.jma.go.jp/bosai/tsunami/data/"
