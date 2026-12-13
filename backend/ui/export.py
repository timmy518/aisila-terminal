"""Write the assembled browser files into a new directory for offline inspection."""
import argparse
from pathlib import Path

from ui.assets import ENTRIES, content


def export(directory):
    """Snapshot every registered entry. Never overwrite an existing path."""
    items = [(name, content(name)) for name in sorted(ENTRIES)]
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in items:
        target = folder / name
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as fp:
            fp.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="a new destination, outside backend/")
    export(parser.parse_args().directory)
