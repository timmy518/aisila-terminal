"""Choose offline expectations from the edition's bundled inputs, independently of its routes."""
from pathlib import Path

import version


def is_public(backend):
    # The two supplemental datasets are shipped together only in the local edition.
    points = (backend / "atlas_data/jp_quake/points.json").is_file()
    areas = (backend / "atlas_data/jp_tsunami/areas_nied.json").is_file()
    if points != areas:
        raise AssertionError("incomplete supplemental data")
    return not points


PUBLIC = is_public(Path(version.__file__).resolve().parent)
