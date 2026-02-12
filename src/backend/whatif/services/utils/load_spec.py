import json
from pathlib import Path
from django.conf import settings
import logging


def load_spec() -> dict:
    
    # Django settings.BASE_DIR 기반으로 경로 설정
    spec_path = Path(settings.BASE_DIR) / 'whatif' / 'whatif_models' / "spec.json"

    if not spec_path.exists():
        raise FileNotFoundError(f"spec.json not found: {spec_path}")
    
    text = spec_path.read_text(encoding="utf-8")
    return json.loads(text)

def spec_feature_map(spec: dict) -> dict:
    return {f["name"]: f for f in spec.get("features", [])}