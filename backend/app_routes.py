"""Wire optional APIs independently so one unavailable data source cannot hide the rest."""

from terminal_app.market import register_market
from terminal_app.lab import register_lab
from terminal_app.regions import register_regions
from terminal_app.atlas import register_atlas
from terminal_app.relay import register_relay
from terminal_app.broker import register_broker
from terminal_app.korea import register_korea
from terminal_app.public_sources import register_public_sources


def install(app, workers):
    register_market(app, workers)
    register_lab(app)
    register_regions(app)
    register_atlas(app)
    register_relay(app)
    register_broker(app, workers)
    register_korea(app)
    register_public_sources(app, workers)
