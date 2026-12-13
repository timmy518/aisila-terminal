"""Keep static assets and generated data relative to the application root."""
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_DIR = os.path.join(BASE, "atlas_assets")
SET_DIR = os.path.join(BASE, "atlas_data")
