"""관제 실시간 자료 등록부."""
from monitoring.aviation.details import live_flight
from monitoring.aviation.layers import live_flights, live_mil
from monitoring.aviation.legs import live_track
from monitoring.aviation.overview import live_world
from monitoring.aviation.summary import live_hot_airports
from monitoring.cameras.korea import live_cams_kr
from monitoring.cameras.windy import live_cams_windy
from monitoring.locations.country import live_country
from monitoring.locations.indicator_map import live_wb
from monitoring.locations.optional import live_frontline, live_gpsjam
from monitoring.locations.outages import live_outages
from monitoring.locations.search import live_search
from monitoring.locations.travel import live_advisories
from monitoring.maritime.catalog import live_dark, live_sanctioned
from monitoring.maritime.details import live_ship
from monitoring.maritime.layers import live_ships
from monitoring.maritime.ports import live_hot_ports
from monitoring.space.orbits import live_sats
from monitoring.space.schedule import live_launches
from monitoring.topics.map import live_news
from monitoring.topics.optional import live_ucdp
from monitoring.topics.person import live_person
from monitoring.topics.social import live_social
from monitoring.topics.trend_map import live_trends
from monitoring.topics.updates import live_conflict
from monitoring.traffic.feeds import live_disaster_kr, live_hazmat_kr
from monitoring.traffic.layers import live_incidents_kr, live_roadworks_kr
from monitoring.traffic.seoul_layer import live_seoul_acc
from monitoring.usgs import live_quakes
from monitoring.warnings import live_kma_warn
from monitoring.weather.alerts import live_gdacs
from monitoring.weather.current import live_weather
from monitoring.weather.events import live_eonet
from monitoring.weather.fires import live_fires
from monitoring.weather.radar import live_radar

LIVE = {"flights": live_flights, "world": live_world, "mil": live_mil, "flight": live_flight, "track": live_track, "ships": live_ships, "sats": live_sats, "launches": live_launches, "quakes": live_quakes, "eonet": live_eonet, "gdacs": live_gdacs,
        "fires": live_fires, "radar": live_radar, "outages": live_outages, "conflict": live_conflict, "ucdp": live_ucdp,
        "advisories": live_advisories, "ship": live_ship, "sanctioned": live_sanctioned, "dark": live_dark, "hot_ports": live_hot_ports, "hot_airports": live_hot_airports, "wb": live_wb, "news": live_news, "trends": live_trends, "social": live_social, "country": live_country, "person": live_person, "cams_kr": live_cams_kr, "cams_windy": live_cams_windy,
        "weather": live_weather, "search": live_search, "incidents_kr": live_incidents_kr, "roadworks_kr": live_roadworks_kr, "kma_warn": live_kma_warn, "seoul_acc": live_seoul_acc,
        "disaster_kr": live_disaster_kr, "hazmat_kr": live_hazmat_kr}
