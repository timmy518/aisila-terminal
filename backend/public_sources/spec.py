"""The server owns the provider contract and allowed options."""
from dataclasses import dataclass
import re
from typing import Callable

from public_sources.errors import SourceError


@dataclass(frozen=True)
class Provider:
    name: str
    card: str
    label: str
    hint: str
    reader: Callable
    choices: dict | None = None
    pattern: str = ""
    vault_name: str = ""
    contract: bool = False
    scheduled: bool = False
    per_hour: int = 60
    spacing: float = 1.5
    docs: str = ""
    budget_group: str = ""
    aliases: tuple = ()

    def validate(self, query):
        if type(query) is not str or not 1 <= len(query) <= 100 or query != query.strip():
            raise SourceError("input")
        if self.choices is not None:
            if query not in self.choices:
                raise SourceError("input")
        elif not self.pattern or not re.fullmatch(self.pattern, query):
            raise SourceError("input")

    def describe(self, available, approved):
        return dict(name=self.name, card=self.card, label=self.label, hint=self.hint,
                    choices=self.choices, credential=self.vault_name, contract=self.contract,
                    ready=(not self.vault_name or self.vault_name in available) and approved,
                    approved=approved, schedule=self.scheduled, docs=self.docs, aliases=list(self.aliases))
