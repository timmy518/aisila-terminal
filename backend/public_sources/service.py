"""Dispatch only approved lookups. Never serialize upstream errors or credentials."""
from base64 import b64encode
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import quote, quote_plus
import json
import os

import secret_vault
from public_sources import archive
from public_sources.errors import SourceError
from public_sources.limits import budget
from public_sources.registry import PROVIDERS


def _approved(spec):
    return not spec.contract or spec.name in os.getenv("AISILA_SOURCE_CONTRACTS", "").split(",")


def describe():
    try:
        available = set(secret_vault.list_names())
    except (secret_vault.VaultError, OSError, ValueError):
        available = set()
    groups = Counter(s.budget_group or s.name for s in PROVIDERS.values())
    return {"services":[dict(s.describe(available, _approved(s)), hourly=s.per_hour, interval=s.spacing,
                             sharing=groups[s.budget_group or s.name]>1) for s in PROVIDERS.values()]}


def resolve(service, query):
    spec = PROVIDERS.get(service) if type(service) is str else None
    if not spec:
        raise SourceError("missing")
    if not _approved(spec):
        raise SourceError("locked")
    spec.validate(query)
    return spec


def contract(service, query, confirm):
    spec = resolve(service, query)
    if not spec.contract or confirm != "check-cost-and-terms":
        raise SourceError("locked")
    return lookup(service, query, consent=True)


def _reflected(raw, credential, service):
    """Reject common HTTP encodings before any provider result can reach the UI."""
    if not credential:
        return False
    patterns = {credential, quote(credential, safe=""), quote_plus(credential),
                json.dumps(credential,ensure_ascii=False)[1:-1]}
    if service == "companies":
        patterns.add(b64encode((credential+":").encode("utf8")).decode("ascii"))
    return any(token and token in raw for token in patterns)


def lookup(service, query, *, lease=None, consent=False):
    spec = resolve(service, query)
    if spec.contract and (not consent or lease is not None):
        raise SourceError("locked")
    credential = secret_vault.get_secret(spec.vault_name) if spec.vault_name else ""
    if spec.vault_name and not credential:
        raise SourceError("disabled")
    with budget.take(spec.budget_group or service, per_hour=spec.per_hour, spacing=spec.spacing):
        try:
            result = spec.reader(query, credential)
            raw = json.dumps(result, ensure_ascii=False, allow_nan=False)
            if _reflected(raw, credential, service):
                raise SourceError("format")
            if len(raw) > 400000:
                raise SourceError("format")
        except SourceError:
            raise
        except (ValueError, TypeError, AttributeError, LookupError, ArithmeticError, RecursionError):
            raise SourceError("format") from None
        result = {**result, "service":service, "card":spec.card,
                  "retrieved":datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if spec.scheduled:
            archive.store(service, query, result, lease=lease)
        return result
