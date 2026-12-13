"""번역 서비스 호출 구성."""
import secret_vault
from translation.apps_script import _translate_gas, _translate_gas_mixed
from translation.gemini import GEMINI_MODELS, _translate_gemini


def providers(conf, lang_of):
    call = {"gemini": lambda batch, src, prompt: _translate_gemini(batch, secret_vault.get_secret("gemini_api_key"), conf.get("gemini_model") or GEMINI_MODELS[0], prompt),
            "apps-script": lambda batch, src, prompt: _translate_gas(batch, secret_vault.get_secret("translate_gas_url"), src) if src else _translate_gas_mixed(batch, secret_vault.get_secret("translate_gas_url"), lang_of)}
    return call
