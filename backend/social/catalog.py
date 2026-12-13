"""소셜 계정 목록."""
from social.platforms import TG
from social.sources.analysis import OSINT
from social.sources.announcements import ALERT
from social.sources.companies import CORP
from social.sources.figures import FIGURES
from social.sources.finance import FINANCE
from social.sources.media import MEDIA
from social.sources.monitoring import MONITOR

FEEDS_SOCIAL = [
    *FIGURES,
    *ALERT,
    *OSINT,
    *MONITOR,
    *FINANCE,
    *CORP,
    *MEDIA,
#     ("ANNA NEWS", TG + "anna_news", "ru", "partisan", 900),
#     ("Colonelcassad", TG + "boris_rozhin", "ru", "partisan", 900),
#     ("Directorate 4", TG + "directorate4", "ru", "partisan", 900),
#     ("Intel Slava", TG + "IntelSlava", "en", "partisan", 900),
    ("Iran News Update", "https://irannewsupdate.com/feed/", "en", "partisan", 1800),
#     ("Military Informant", TG + "milinfolive", "ru", "partisan", 900),
#     ("ParsToday Russian 🇮🇷", TG + "parstodayrussian", "ru", "partisan", 900),
#     ("Press TV (텔레그램)", TG + "presstv", "en", "partisan", 1800),
#     ("Readovka", TG + "readovkanews", "ru", "partisan", 900),
#     ("Rybar", TG + "rybar", "ru", "partisan", 900),
#     ("Two Majors", TG + "dva_majors", "ru", "partisan", 900),
#     ("Tynu40k Goblina (oper.ru)", TG + "oper_goblin", "ru", "partisan", 900),
#     ("U_G_M", TG + "ukr_g_m", "uk", "partisan", 900),
#     ("WarGonzo", TG + "wargonzo", "ru", "partisan", 1800),
#     ("АЗИАТАРЬ", TG + "rybar_pacific", "ru", "partisan", 900),
#     ("АМЕРИКАРЬ", TG + "rybar_america", "ru", "partisan", 900),
#     ("АФРИКАРЬ", TG + "rybar_africa", "ru", "partisan", 900),
#     ("Балканская сплетница", TG + "balkanossiper", "ru", "partisan", 900),
#     ("БелВПО", TG + "belarus_vpo", "ru", "partisan", 900),
#     ("Буданбай — Казахстан и Центральная Азия", TG + "grpatkz", "uk", "partisan", 900),
#     ("ГАСПАРЯН", TG + "asgasparyan", "ru", "partisan", 900),
#     ("ГРИГОРЬЕВ", TG + "maximgrigoryev", "ru", "partisan", 900),
#     ("ЕВРОПАРЬ", TG + "evropar", "ru", "partisan", 900),
#     ("Игорь Коротченко", TG + "igor_korotchenko", "ru", "partisan", 900),
#     ("КАВКАЗАРЬ", TG + "caucasar", "ru", "partisan", 900),
#     ("ЛАТИНАРЬ", TG + "rybar_latam", "ru", "partisan", 900),
#     ("Мир Михаила Онуфриенко", TG + "mikle1on", "ru", "partisan", 900),
#     ("Новости сегодня", TG + "listnewsru", "ru", "partisan", 900),
#     ("Общественная палата РФ | ОП РФ", TG + "oprf_official", "ru", "partisan", 900),
#     ("ОРИЕНТАРЬ", TG + "rybar_mena", "ru", "partisan", 900),
#     ("Скурлатов live", TG + "skurlatovlive", "ru", "partisan", 900),
#     ("СЛУЦКИЙ", TG + "slutsky_l", "ru", "partisan", 900),
#     ("СОЛОВЬЁВ", TG + "solovievlive", "ru", "partisan", 900),
#     ("ТУРАНАРЬ", TG + "rybar_stan", "ru", "partisan", 900),
]
