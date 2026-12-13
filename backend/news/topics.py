"""공통 기사 주제 판정."""
import re

RE_CRYPTO = re.compile(r"비트코인|이더리움|가상자산|암호화폐|코인|스테이블|bitcoin|crypto|ethereum|stablecoin|\bbtc\b", re.I)
# 종합·정치 피드는 제목 키워드로 다시 나눈다 (위에서부터 먼저 걸리는 분류)
RE_GENERAL = [
    ("war", re.compile(r"전쟁|공습|미사일|휴전|종전|교전|침공|폭격|포격|피격|파병|봉쇄|후티|하마스|헤즈볼라|나토|제재|정상회담|외교|핵무기|핵협상|핵시설|핵실험|비핵화|군사"
                       r"|우크라|러시아|이스라엘|가자지구|호르무즈|(?<![가-힣])이란|(?<![가-힣])북한|北"  # '~이란'(조사)과 나라 이름을 구분
                       r"|\bwar\b|airstrike|air strike|strikes? on|missile|drone|shelling|ceasefire|invasion|offensive|frontline"
                       r"|houthi|hamas|hezbollah|ukrain|gaza|\bnato\b|sanction|military|troops|\barmy\b|hostage|nuclear|diplomat"
                       # 영어 밖의 외국어 피드(10-26): 일본어·중국어(간체·번체)·아랍어·러시아어·프랑스어·독일어·스페인어
                       r"|戦争|戦闘|ミサイル|空爆|砲撃|攻撃|停戦|侵攻|北朝鮮|自衛隊|核実験|退避"
                       r"|战争|戰爭|导弹|飛彈|空袭|空襲|炮击|砲擊|停火|入侵|朝鲜|北韓|军事|軍事|撤侨|撤僑|解放军|解放軍"
                       r"|حرب|صاروخ|صواريخ|غارة|غارات|قصف|هجوم|عسكري|اجتياح|إطلاق النار|كوريا"
                       r"|войн|ракет|обстрел|удар|вторжени|перемири|военн|КНДР|Пхеньян|эвакуац"
                       r"|guerre|frappes?\b|corée du nord|militaire|bombardement|cessez-le-feu"
                       r"|krieg|rakete|luftangriff|nordkorea|militär|waffenruhe"
                       r"|guerra|misil|bombardeo|corea del norte|\bmilitar\b|alto el fuego"
                       # 10-27에 더한 언어: 튀르키예어·우크라이나어 / 페르시아어·우르두어·히브리어 / 힌디어·벵골어 / 인도네시아·말레이어·베트남어·태국어
                       #   / 폴란드어·네덜란드어·북유럽·핀란드어 / 이탈리아어·포르투갈어·헝가리어·체코어·루마니아어·그리스어 / 아프리카·중앙아시아·미얀마·타밀어
                       #   (짧아서 다른 낱말에 섞이는 것은 뺐다: 이탈리아어 vita·rata, 인도네시아어 perangkat 등)
                       r"|savaş|füze|saldırı|ateşkes|kuzey kore|війн|обстріл|евакуац"
                       r"|جنگ|موشک|حمله|پهپاد|کره شمالی|میزائل|حملہ|מלחמ|טילים|תקיפ|הפסקת אש|צפון קוריאה"
                       r"|युद्ध|मिसाइल|हमला|हमले|उत्तर कोरिया|যুদ্ধ|ক্ষেপণাস্ত্র|হামলা"
                       r"|\bperang\b|rudal|serangan udara|gencatan senjata|korea utara|peluru berpandu|chiến tranh|tên lửa|không kích|triều tiên|สงคราม|ขีปนาวุธ|เกาหลีเหนือ"
                       r"|wojn|rakiet|ostrzał|korea północna|oorlog|noord-korea|\braket|missil|\bkrig|\bsota\b|\bsodan\b|ohjus|pohjois-korea"
                       r"|corea del nord|bombardament|míssil|mísseis|coreia do norte|bombardeio|cessar-fogo|háború|rakéta|észak-korea|válk|severní korea"
                       r"|război|rachet|coreea de nord|πόλεμ|πύραυλ|βόρεια κορέα"
                       r"|kombora|dagaal|ጦርነት|ሚሳኤል|جګړه|توغندي|urush|согуш|müharibə|စစ်ပွဲ|ဒုံးကျည်|ஏவுகணை"
                       # 10-27 2차 언어: 남슬라브·슬로바키아·슬로베니아 / 아이슬란드·벨라루스·알바니아·리투아니아·라트비아 / 인도 여러 말·싱할라 / 티그리냐·오로모·이그보·르완다 (요루바어 ogun은 나이지리아 오군주와, 남슬라브 rat은 이탈리아어 rata와, 알바니아어 luft는 독일어 Luft·Lufthansa와 겹쳐 쓰지 않았다)
                       r"|projektil|granatir|\bvojn|\bvojsk|stríð|вайн|\blufta\b|\bluftë|\bkaras\b|\bkarš\b|યુદ્ધ|యుద్ధ|യുദ്ധ|ਜੰਗ|ਯੁੱਧ|යුද්ධ|ውግእ|waraana|\bagha\b|intambara"
                       # 10-27 3차 언어: 조지아·아르메니아·카자흐·타지크·투르크멘·마케도니아·크메르·에스토니아
                       r"|ომი|ომის|ომში|պատերազմ|соғыс|ҷанг|\buruş|војн|សង្គ្រាម|\bsõda|\bsõja"
                       # 10-27 5차 언어: 몽골어
                       r"|дайн", re.I)),
    ("market", re.compile(r"증시|코스피|코스닥|주가|금리|연준|환율|물가|실적|관세|나스닥|국채|유가"
                          r"|\bstocks?\b|\bshares\b|\bfed\b|inflation|tariff|earnings|wall street|nasdaq|treasur|\bbonds?\b|yields?\b"
                          r"|rate cut|rate hike|interest rate|central bank|\boil\b|crude|\bopec|\bgdp\b|recession|econom|investor|\bipo\b", re.I)),
    ("politics", re.compile(r"대통령|국회|선거|총리|여당|야당|트럼프|백악관|의회"
                            r"|president|election|congress|senate|white house|trump|parliament|prime minister|\bvote|government|republican|democrat", re.I)),
]


def _classify(title, default):
    if default == "crypto" or RE_CRYPTO.search(title): return "crypto"
    if default == "market":  # 시장 피드에 섞여 오는 분쟁 소식만 따로 뺀다
        return "war" if RE_GENERAL[0][1].search(title) else default
    for cat, pattern in RE_GENERAL:
        if pattern.search(title): return cat
    return default
