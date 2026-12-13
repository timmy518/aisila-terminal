"""Build the login and account page from a fixed local inventory."""
from pathlib import Path

DIRECTORY = Path(__file__).with_name("forms")
PARTS = (
    "theme.css",
    "login.html",
    "setup.html",
    "recovery.html",
    "change.html",
    "mail.html",
    "shared.js",
    "sections.js",
    "populate.js",
    "navigation.js",
    "sign_in.js",
    "recovery.js",
    "actions.js",
)


def assemble():
    text = (DIRECTORY / "page.html").read_text(encoding="utf-8")
    for name in PARTS:
        token = f"<!-- {name} -->\n"
        if text.count(token) != 1:
            raise ValueError("Missing or repeated account fragment: " + name)
        text = text.replace(token, (DIRECTORY / name).read_text(encoding="utf-8"))
    return text


PAGE = assemble()
