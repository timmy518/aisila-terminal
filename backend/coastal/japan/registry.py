"""일본 쓰나미·부표 레이어 등록."""
from coastal.buoys.layer import layer_dart
from coastal.japan.layer import layer_tsunami

LAYERS = {"jp_tsunami": layer_tsunami, "jp_dart": layer_dart}
