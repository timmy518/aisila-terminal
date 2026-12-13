"""Substitute only the inclusions declared in manifest order."""
import re


def assemble(parts, read):
    shell = read(parts[0])
    includes = iter(parts[1:])

    def insert(match):
        name = match[1].decode("ascii")
        if name != next(includes, None):
            raise ValueError("UI include order differs from manifest")
        return read(name)

    value = re.sub(rb"/\* @include ([a-z0-9_./]+) \*/(?:\r?\n|$)", insert, shell)
    if next(includes, None) is not None:
        raise ValueError("unused UI fragment")
    return value
