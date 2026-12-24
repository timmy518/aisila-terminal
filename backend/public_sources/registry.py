"""List of explicit adapters. Registering a source never connects to it."""
from public_sources import gazette
from public_sources import statcan
from public_sources import socrata
from public_sources import companies, labels
from public_sources import places
from public_sources import datagov
from public_sources import lei
from public_sources import charities
from public_sources import youtube
from public_sources import factcheck
from public_sources import weather
from public_sources import chain
from public_sources import opencompanies
from public_sources import airports
from public_sources import papers
from public_sources import preprints
from public_sources import alex
from public_sources import gdelt
from public_sources import spending
from public_sources import ted
from public_sources.spec import Provider

_ADAPTERS = (
    Provider("ted", "D119", "TED · EU 공공조달", "공고 번호 · 예 123456-2025",
             ted.lookup, pattern=ted.PUBLICATION, per_hour=24, spacing=3,
             docs="https://docs.ted.europa.eu/api/latest/search.html"),
    Provider("spending", "D117", "USAspending · 미국 연방 약정액", "원계약 유형",
             spending.lookup, choices=spending.TOPICS, per_hour=12, spacing=6,
             docs="https://api.usaspending.gov/docs/endpoints"),
    Provider("gdelt", "D075", "GDELT · 일별 보도량", "공개 주제",
             gdelt.lookup, choices=gdelt.TOPICS, per_hour=12, spacing=10,
             docs="https://blog.gdeltproject.org/gdelt-2-0-api-now-supports-raw-result-counts/"),
    Provider("openalex", "D116", "OpenAlex", "문헌 제목 또는 DOI",
             alex.lookup, pattern=papers.QUERY, vault_name="osint_openalex_key",
             contract=True, per_hour=12, spacing=8, docs="https://developers.openalex.org/api-reference/works"),
    Provider("arxiv", "C04-52", "arXiv · 판본 대조", "공개 논문 ID · 필요하면 v1 등 판본 포함",
             preprints.lookup, pattern=preprints.IDENTIFIER, per_hour=24, spacing=5,
             docs="https://info.arxiv.org/help/api/tou.html"),
    Provider("crossref", "C43-14", "Crossref", "논문 제목 또는 DOI · URL 제외",
             papers.crossref, pattern=papers.QUERY, per_hour=30, spacing=4,
             docs="https://www.crossref.org/documentation/retrieve-metadata/rest-api/"),
    Provider("aeroapi", "C47-04", "FlightAware · 공항 지연", "공항 단위 지연 공지",
             airports.delays, choices=airports.CHOICES, vault_name="osint_flightaware_key",
             contract=True, per_hour=6, spacing=15, docs="https://www.flightaware.com/commercial/aeroapi/"),
    Provider("fr24", "C47-05", "Flightradar24 · 전일 집계", "공항별 운항 요약 건수 · 전일 UTC",
             airports.counts, choices=airports.CHOICES, vault_name="osint_fr24_token",
             contract=True, per_hour=6, spacing=15, docs="https://fr24api.flightradar24.com/docs/endpoints/overview"),
    Provider("opencorporates", "C68-10", "OpenCorporates", "여러 관할에서 확인할 법인명",
             opencompanies.lookup, pattern=labels.TEXT_PATTERN, vault_name="osint_opencorporates_key",
             contract=True, per_hour=12, spacing=10, docs="https://api.opencorporates.com/documentation/API-Reference"),
    Provider("etherscan", "C62-03", "Etherscan · Gas Oracle", "네트워크 전체 지표",
             chain.lookup, choices={"gas":"Ethereum 메인넷 · 수수료와 블록 사용률"},
             vault_name="osint_etherscan_key", contract=True, per_hour=12, spacing=10,
             docs="https://docs.etherscan.io/api-reference/endpoint/gasoracle"),
    Provider("openweather", "C12-01", "OpenWeather · 현재 기상", "공개 도시 중심을 고르세요",
             weather.lookup, choices=weather.CHOICES, vault_name="osint_weather_key",
             contract=True, per_hour=12, spacing=8, docs="https://openweathermap.org/current"),
    Provider("factcheck", "D029", "Google Fact Check Tools", "공개 주장 또는 주제 · 개인 정보 제외",
             factcheck.lookup, pattern=labels.TEXT_PATTERN, vault_name="osint_factcheck_key",
             docs="https://developers.google.com/fact-check/tools/api/reference/rest/v1alpha1/claims/search"),
    Provider("youtube", "C26-06", "YouTube · 공개 영상", "공개 영상 ID 11자리 · URL 제외",
             youtube.video, pattern=youtube.VIDEO, vault_name="osint_youtube_key", aliases=("C26-02",),
             docs="https://developers.google.com/youtube/v3/docs/videos/list"),
    Provider("channel", "C26-08", "YouTube · 기관 채널", "공식 채널 ID · UC로 시작하는 24자리",
             youtube.channel, pattern=youtube.CHANNEL, vault_name="osint_youtube_key", budget_group="youtube",
             docs="https://developers.google.com/youtube/v3/docs/channels/list"),
    Provider("nonprofit", "C75-09", "ProPublica · Nonprofit Explorer", "미국 비영리 법인명 또는 EIN 9자리",
             charities.lookup, pattern=labels.TEXT_PATTERN, per_hour=24, spacing=3,
             docs="https://projects.propublica.org/nonprofits/api/"),
    Provider("gleif", "D104", "GLEIF · LEI", "법인명 또는 LEI 20자리",
             lei.lookup, pattern=labels.TEXT_PATTERN, per_hour=40,
             docs="https://www.gleif.org/en/lei-data/gleif-api"),
    Provider("datagov", "C51-05", "Data.gov", "공공 데이터 주제 · 예) climate",
             datagov.lookup, pattern=labels.TEXT_PATTERN, vault_name="osint_datagov_key",
             docs="https://resources.data.gov/catalog-api/"),
    Provider("places", "C61-01", "GeoNames", "도시 또는 마을 이름 · 예) 서울",
             places.lookup, pattern=labels.PLACE_PATTERN, vault_name="osint_geonames_user",
             docs="https://www.geonames.org/export/web-services.html"),
    Provider("companies", "C68-07", "Companies House", "영국 법인명 또는 법인 번호",
             companies.lookup, pattern=labels.TEXT_PATTERN, vault_name="osint_companies_key",
             docs="https://developer.company-information.service.gov.uk/get-started/"),
    Provider("nyc", "C51-12", "Socrata · 뉴욕시", "뉴욕시 공개 연간 통계",
             socrata.lookup, choices=socrata.CHOICES, scheduled=True, per_hour=24, spacing=3,
             docs="https://dev.socrata.com/docs/endpoints.html"),
    Provider("statcan", "C76-02", "Statistics Canada", "캐나다 경제지표 · 최근 60개 기간",
             statcan.lookup, choices=statcan.INDICATORS, scheduled=True, per_hour=45,
             docs="https://www.statcan.gc.ca/en/developers/wds/user-guide"),
    Provider("vector", "C76-02", "Statistics Canada · 직접 지정", "공개 시계열 벡터 번호 · v 제외 숫자만 입력",
             statcan.lookup, pattern=r"[1-9][0-9]{0,9}", per_hour=45, budget_group="statcan",
             docs="https://www.statcan.gc.ca/en/developers/wds/user-guide"),
    Provider("gazette", "C76-03", "Canada Gazette", "부문을 골라 발행 목록을 확인합니다.",
             gazette.lookup, choices=gazette.PARTS, scheduled=True, per_hour=18,
             docs="https://gazette.gc.ca/rss/sc-rb-eng.html"),
)
PROVIDERS = {spec.name:spec for spec in _ADAPTERS}
if len(PROVIDERS) != len(_ADAPTERS):
    raise RuntimeError("Duplicate public source")
