"""주제별 전문 매체."""

ECONOMY = [
    # ======== 10-27 7차 추가 (115개 피드) ========
    # 경제
    ("DigiTimes", "https://www.digitimes.com/rss/daily.xml", "en", "general", 1800),
    ("BusinessWorld", "https://www.bworldonline.com/feed/", "en", "general", 1800),
    ("Hindu BusinessLine", "https://www.thehindubusinessline.com/feeder/default.rss", "en", "general", 1800),
    ("ダイヤモンド・オンライン", "https://diamond.jp/list/feed/rss/dol", "ja", "general", 1800),
    ("プレジデントオンライン", "https://president.jp/list/rss", "ja", "general", 1800),
    ("ITmedia ビジネス", "https://rss.itmedia.co.jp/rss/2.0/business.xml", "ja", "general", 1800),
    ("Arabian Business", "https://www.arabianbusiness.com/feed", "en", "general", 1800),
    ("Bloomberg HT", "https://www.bloomberght.com/rss", "tr", "general", 1800),
    ("Expansión", "https://e00-expansion.uecdn.es/rss/portada.xml", "es", "general", 1800),
    ("Jornal de Negócios", "https://www.jornaldenegocios.pt/rss", "pt", "general", 1800),
    ("WirtschaftsWoche", "https://www.wiwo.de/contentexport/feed/rss/schlagzeilen", "de", "general", 1800),
    ("manager magazin", "https://www.manager-magazin.de/news/index.rss", "de", "general", 1800),
    ("Dagens Industri", "https://www.di.se/rss", "sv", "general", 1800),
    ("E24", "https://e24.no/rss", "no", "general", 1800),
    ("Bankier.pl", "https://www.bankier.pl/rss/wiadomosci.xml", "pl", "general", 1800),
    ("Portfolio.hu", "https://www.portfolio.hu/rss/all.xml", "hu", "general", 1800),
    ("Ziarul Financiar", "https://www.zf.ro/rss", "ro", "general", 1800),
    ("Prime", "https://1prime.ru/export/rss2/index.xml", "ru", "general", 1800),
    ("Finmarket", "https://www.finmarket.ru/rss/mainnews.asp", "ru", "general", 1800),
    ("City A.M.", "https://www.cityam.com/feed/", "en", "general", 1800),
    ("This is Money", "https://www.thisismoney.co.uk/money/index.rss", "en", "general", 1800),
    ("Euractiv", "https://www.euractiv.com/feed/", "en", "general", 1800),
    ("Valor Econômico", "https://valor.globo.com/rss/valor", "pt", "general", 1800),
    ("Exame", "https://exame.com/feed/", "pt", "general", 1800),
    ("InfoMoney", "https://www.infomoney.com.br/feed/", "pt", "general", 1800),
    ("Expansión 멕시코", "https://expansion.mx/rss", "es", "general", 1800),
    ("Quartz", "https://qz.com/rss", "en", "general", 1800),
    ("Forbes", "https://www.forbes.com/business/feed/", "en", "general", 1800),
    ("Nairametrics", "https://nairametrics.com/feed/", "en", "general", 1800),
    ("Business Daily Africa", "https://www.businessdailyafrica.com/bd/rss.xml", "en", "general", 1800),
    ("Business Insider Africa", "https://africa.businessinsider.com/rss", "en", "general", 1800),
]

TECH_SCIENCE = [
    # 기술
    ("TechNode", "https://technode.com/feed/", "en", "general", 1800),
    ("Pandaily", "https://pandaily.com/feed/", "en", "general", 1800),
    ("e27", "https://e27.co/feed/", "en", "general", 1800),
    ("Inc42", "https://inc42.com/feed/", "en", "general", 1800),
    ("Gadgets 360", "https://feeds.feedburner.com/gadgets360-latest", "en", "general", 1800),
    ("TechCabal", "https://techcabal.com/feed/", "en", "general", 1800),
    ("heise online", "https://www.heise.de/rss/heise-atom.xml", "de", "general", 1800),
    ("Golem", "https://rss.golem.de/rss.php?feed=RSS2.0", "de", "general", 1800),
    ("Numerama", "https://www.numerama.com/feed/", "fr", "general", 1800),
    ("Xataka", "https://www.xataka.com/feedburner.xml", "es", "general", 1800),
    ("Tecnoblog", "https://tecnoblog.net/feed/", "pt", "general", 1800),
    ("Habr", "https://habr.com/ru/rss/all/all/", "ru", "general", 1800),
    ("ITmedia NEWS", "https://rss.itmedia.co.jp/rss/2.0/itmedia_all.xml", "ja", "general", 1800),
    ("GIGAZINE", "https://gigazine.net/news/rss_2.0/", "ja", "general", 1800),
    ("IT之家", "https://www.ithome.com/rss/", "zh", "general", 1800),
    ("The Next Web", "https://thenextweb.com/feed", "en", "general", 1800),
    ("Gizmodo", "https://gizmodo.com/feed", "en", "general", 1800),
    ("Mashable", "https://mashable.com/feeds/rss/all", "en", "general", 1800),
    ("CNET", "https://www.cnet.com/rss/news/", "en", "general", 1800),
    ("EE Times", "https://www.eetimes.com/feed/", "en", "general", 1800),
    ("Semiconductor Engineering", "https://semiengineering.com/feed/", "en", "general", 1800),
    ("The Elec", "https://www.thelec.net/rss/allArticle.xml", "en", "general", 1800),
    ("MIT Technology Review", "https://www.technologyreview.com/feed/", "en", "general", 1800),
    ("IEEE Spectrum", "https://spectrum.ieee.org/feeds/feed.rss", "en", "general", 1800),
    ("The Decoder", "https://the-decoder.com/feed/", "en", "general", 1800),
    ("Electrek", "https://electrek.co/feed/", "en", "general", 1800),
    ("CleanTechnica", "https://cleantechnica.com/feed/", "en", "general", 1800),
    # 과학
    ("Nature", "https://www.nature.com/nature.rss", "en", "general", 1800),
    ("Science", "https://www.science.org/rss/news_current.xml", "en", "general", 1800),
    ("Scientific American", "http://rss.sciam.com/ScientificAmerican-Global", "en", "general", 1800),
    ("Phys.org", "https://phys.org/rss-feed/", "en", "general", 1800),
    ("ScienceDaily", "https://www.sciencedaily.com/rss/all.xml", "en", "general", 1800),
    ("Quanta Magazine", "https://www.quantamagazine.org/feed/", "en", "general", 1800),
    ("Futura Sciences", "https://www.futura-sciences.com/rss/actualites.xml", "fr", "general", 1800),
    ("Universe Today", "https://www.universetoday.com/feed/", "en", "general", 1800),
    ("NASA", "https://www.nasa.gov/feed/", "en", "general", 1800),
    ("ESA", "https://www.esa.int/rss/news.rss", "en", "general", 1800),  # 'ESA Space News' — 옛 Space_News 피드는 404, ESA 의 TopNews 피드 주소가 여기로 영구 넘김(301)
]

ENVIRONMENT_HEALTH = [
    # 환경
    ("Inside Climate News", "https://insideclimatenews.org/feed/", "en", "general", 1800),
    ("Grist", "https://grist.org/feed/", "en", "general", 1800),
    ("Mongabay", "https://news.mongabay.com/feed/", "en", "general", 1800),
    ("Climate Home News", "https://www.climatechangenews.com/feed/", "en", "general", 1800),
    ("Yale Environment 360", "https://e360.yale.edu/feed.xml", "en", "general", 1800),
    ("Eco-Business", "https://www.eco-business.com/feeds/all/", "en", "general", 1800),
    ("The Watchers", "https://watchers.news/feed/", "en", "general", 1800),
    # 보건
    ("Endpoints News", "https://endpts.com/feed/", "en", "general", 1800),
    ("MedPage Today", "https://www.medpagetoday.com/rss/headlines.xml", "en", "general", 1800),
    ("BMJ", "https://www.bmj.com/rss/recent.xml", "en", "general", 1800),
    ("Health Policy Watch", "https://healthpolicy-watch.news/feed/", "en", "general", 1800),
    ("KFF Health News", "https://kffhealthnews.org/feed/", "en", "general", 1800),
    ("Medical Xpress", "https://medicalxpress.com/rss-feed/", "en", "general", 1800),
    # 에너지
    ("pv magazine", "https://www.pv-magazine.com/feed/", "en", "general", 1800),
    ("electrive", "https://www.electrive.com/feed/", "en", "general", 1800),
    # 농식품
    ("AgFunderNews", "https://agfundernews.com/feed", "en", "general", 1800),
    ("Successful Farming", "https://feeds-api.dotdashmeredith.com/v1/rss/google/77cb61c1-0387-45bf-80e6-3f2976e90672", "en", "general", 1800),
    # 물류
    ("Supply Chain Dive", "https://www.supplychaindive.com/feeds/news/", "en", "general", 1800),
    ("Air Cargo News", "https://www.aircargonews.net/feed/", "en", "general", 1800),
]

SOCIETY_CULTURE = [
    # 법·인권
    ("SCOTUSblog", "https://www.scotusblog.com/feed/", "en", "general", 1800),
    ("Amnesty International", "https://www.amnesty.org/en/feed/", "en", "general", 1800),
    ("CPJ", "https://cpj.org/feed/", "en", "general", 1800),
    # 인도주의
    ("Global Voices", "https://globalvoices.org/feed/", "en", "general", 1800),
    # 사회
    ("Religion News Service", "https://religionnews.com/feed/", "en", "general", 1800),
    ("Crux", "https://cruxnow.com/feed", "en", "general", 1800),
    # 문화
    ("The Art Newspaper", "https://www.theartnewspaper.com/rss.xml", "en", "soft", 1800),
    ("Artnet News", "https://news.artnet.com/feed", "en", "soft", 1800),
    ("Literary Hub", "https://lithub.com/feed/", "en", "soft", 1800),
    ("WWD", "https://wwd.com/feed/", "en", "soft", 1800),
    ("Business of Fashion", "https://www.businessoffashion.com/arc/outboundfeeds/rss/", "en", "soft", 1800),
    ("Eater", "https://www.eater.com/rss/index.xml", "en", "soft", 1800),
    ("Screen Daily", "https://www.screendaily.com/45202.rss", "en", "soft", 1800),
    ("Bollywood Hungama", "https://www.bollywoodhungama.com/feed/", "en", "soft", 1800),
    ("Anime News Network", "https://www.animenewsnetwork.com/all/rss.xml", "en", "soft", 1800),
    # 스포츠
    ("ESPNcricinfo", "https://www.espncricinfo.com/rss/content/story/feeds/0.xml", "en", "soft", 1800),
    ("Marca", "https://e00-marca.uecdn.es/rss/portada.xml", "es", "soft", 1800),
    ("AS", "https://feeds.as.com/mrss-s/pages/as/site/as.com/portada/", "es", "soft", 1800),
    ("L'Équipe", "https://dwh.lequipe.fr/api/edito/rss?path=/", "fr", "soft", 1800),
    ("kicker", "https://newsfeed.kicker.de/news/aktuell", "de", "soft", 1800),
    ("Olé", "https://www.ole.com.ar/rss/ultimas-noticias/", "es", "soft", 1800),
    ("Sport-Express", "https://www.sport-express.ru/services/materials/news/basketball/se/", "ru", "soft", 1800),
    # 게임
    ("IGN", "https://feeds.feedburner.com/ign/all", "en", "soft", 1800),
    ("Kotaku", "https://kotaku.com/rss", "en", "soft", 1800),
    ("Polygon", "https://www.polygon.com/rss/index.xml", "en", "soft", 1800),
    ("Eurogamer", "https://www.eurogamer.net/feed", "en", "soft", 1800),
    ("GameSpot", "https://www.gamespot.com/feeds/news/", "en", "soft", 1800),
    ("4Gamer", "https://www.4gamer.net/rss/index.xml", "ja", "soft", 1800),
]
