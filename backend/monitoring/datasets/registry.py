"""관제 정적 자료 등록부."""
from monitoring.cameras.catalog import build_cams
from monitoring.datasets.airports import build_airports
from monitoring.datasets.cables import build_cables, build_landing
from monitoring.datasets.countries import build_countries, build_countries_poly
from monitoring.datasets.embassies import build_embassies
from monitoring.datasets.institutions import build_gov
from monitoring.datasets.people import build_people
from monitoring.datasets.places import build_places
from monitoring.datasets.plants import build_plants
from monitoring.datasets.ports import build_ports
from monitoring.datasets.resources import build_resources
from monitoring.datasets.sanctions import build_sanctions
from monitoring.datasets.storage import SETS

def register_datasets():
    SETS.update({"resources": (build_resources, 180), "embassies": (build_embassies, 90), "countries": (build_countries, 90), "countries_poly": (build_countries_poly, 365), "places": (build_places, 365), "airports": (build_airports, 60), "plants": (build_plants, 365),
            "ports": (build_ports, 180), "gov": (build_gov, 30), "people": (build_people, 2), "cams": (build_cams, 3)})

    SETS["sanctions"] = (build_sanctions, 7)
