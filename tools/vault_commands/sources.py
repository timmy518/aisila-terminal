"""설정·환경·로그인 파일에서 이관할 항목 수집."""
import json
import os

import secret_vault
from vault_commands.env_file import _parse_env
from vault_commands.paths import _auth_file, _env_file, _settings_file


def _collect_plaintext_sources():
    """기존 평문 3곳(settings.json·.env·auth.json)에서 암호화 대상 {키이름: 값}만 메모리로 수집한다."""
    collected = {}
    sources = {"settings": [], "env": [], "auth": []}

    sfile = _settings_file()
    if os.path.isfile(sfile):
        with open(sfile, "r", encoding="utf-8") as f:
            sdata = json.load(f)
        if isinstance(sdata, dict):
            for k in sorted(secret_vault.SETTINGS_SECRET_KEYS):
                v = str(sdata.get(k) or "").strip()
                if v:
                    collected[k] = v
                    sources["settings"].append(k)

    efile = _env_file()
    edata = _parse_env(efile)
    for k in sorted(secret_vault.ENV_SECRET_KEYS):
        v = str(edata.get(k) or "").strip()
        if v:
            collected[k] = v
            sources["env"].append(k)

    afile = _auth_file()
    if os.path.isfile(afile):
        with open(afile, "r", encoding="utf-8") as f:
            adata = json.load(f)
        if isinstance(adata, dict):
            for old_k, vault_k in (("secret", "auth.secret"), ("api_token", "auth.api_token")):
                v = str(adata.get(old_k) or "").strip()
                if v:
                    collected[vault_k] = v
                    sources["auth"].append(vault_k)
            mail = adata.get("mail")
            if isinstance(mail, dict):
                mp = str(mail.get("pass") or "").strip()
                if mp:
                    collected["auth.mail_pass"] = mp
                    sources["auth"].append("auth.mail_pass")

    return collected, sources
