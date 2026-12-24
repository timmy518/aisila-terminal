"""보관함 항목 이름 분류."""

# settings.json 에서 분리해 암호화 보관하는 민감 항목 (API 키·토큰·메일·연락처·DDNS)
SETTINGS_SECRET_KEYS = frozenset({
    "gemini_api_key",
    "claude_api_key",
    "translate_gas_url",
    "aisstream_key",
    "opensky_client_id",
    "opensky_client_secret",
    "its_kr_key",
    "ex_key",
    "data_go_kr_key",
    "data_go_kr_cam_key",
    "t_data_key",
    "utic_key",
    "windy_webcams_key",
    "ucdp_token",
    "finnhub_key",
    "toss_client_id",
    "toss_client_secret",
    "ecos_key",
    "kma_key",
    "seoul_key",
    "seoul_acc_key",
    "vworld_key",
    "kakao_rest_key",
    "tmap_app_key",
    "naver_client_id",
    "naver_client_secret",
    "gg_data_key",
    "ioc_slsmf_key",
    "tipranks_api_key",
    "marketdata_token",  # 파생 탭 옵션 자료 (12-08, market.OPT_KEYS)
    "alpaca_key_id",
    "alpaca_secret",
    "tradytics_key",
    "fish_key",
    "mail_user",
    "mail_pass",
    "mail_to",
    "sec_contact",
    "nas_ddns",
})
# .env 에서 분리해 암호화 보관하는 API 키
ENV_SECRET_KEYS = frozenset({
    "POLYGON_API_KEY",
    "DART_API_KEY",
})
# auth.json 에서 분리해 암호화 보관하는 인증 비밀값 (user.hash/salt 는 단방향 해시라 auth.json 유지)
AUTH_SECRET_KEYS = frozenset({
    "auth.api_token",
    "auth.secret",
    "auth.mail_pass",
})
# Public-source credentials are vault-only. They have no plaintext settings fallback.
SOURCE_SECRET_KEYS = frozenset({
    "osint_openalex_key",
    "osint_flightaware_key",
    "osint_fr24_token",
    "osint_opencorporates_key",
    "osint_etherscan_key",
    "osint_weather_key",
    "osint_factcheck_key",
    "osint_youtube_key",
    "osint_companies_key",
    "osint_geonames_user",
    "osint_datagov_key",
})
ALL_SECRET_KEYS = SETTINGS_SECRET_KEYS | ENV_SECRET_KEYS | AUTH_SECRET_KEYS | SOURCE_SECRET_KEYS


def is_secret_key(name):
    return str(name or "") in ALL_SECRET_KEYS
