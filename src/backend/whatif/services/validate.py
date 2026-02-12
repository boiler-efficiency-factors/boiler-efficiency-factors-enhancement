from .utils.load_spec import spec_feature_map
from workspace.ml_pipelines.utils.load import load

def validate_changes(spec: dict, changes: list[dict]) -> tuple[bool, list[dict]]:
    errors = []
    fmap = spec_feature_map(spec)

    start_date = "2025-09-01"
    end_date = "2025-09-14"

    df = None
    if any(ch.get("op") == "delta" for ch in changes):
        df = load(start_date, end_date)  # :contentReference[oaicite:2]{index=2}
        if df is None or df.empty:
            df = None
    

    for i, ch in enumerate(changes):
        feat = ch["feature"]
        op = ch["op"]
        val = ch["value"]
        base_path = f"changes[{i}]"

        if feat not in fmap:
            errors.append({
                "code": "FEATURE_NOT_ALLOWED",
                "path": f"{base_path}.feature",
                "message": f"'{feat}'는 이 모델에서 허용되지 않습니다."
            })
            continue

        f = fmap[feat]
        mn = f.get("min")
        # max = f.get("max")

        # set은 범위 검사(있을 때만)
        if op == "set":
            if mn is not None and val <= mn:
                errors.append({
                    "code": "OUT_OF_RANGE",
                    "path": f"{base_path}.value",
                    "message": f"{feat}는 {mn}보다 커야 합니다."
                })
            # if max is not None and val > max:
            #     errors.append({
            #         "code": "OUT_OF_RANGE",
            #         "path": f"{base_path}.value",
            #         "message": f"{feat}는 {min}~{max} 범위여야 합니다."
            #     })
        elif op == "delta":
            if df is None or mn is None:
                continue

            if feat not in df.columns:
                errors.append({
                    "code": "FEATURE_MISSING_IN_DATA",
                    "path": f"{base_path}.feature",
                    "message": f"데이터에 '{feat}' 컬럼이 없어 delta 검증을 할 수 없습니다."
                })
                continue

            s = df[feat]
            if s.dropna().empty:
                continue

            new_val_min = float(s.min()) + float(val)
            if new_val_min <= mn:
                errors.append({
                    "code": "OUT_OF_RANGE",
                    "path": f"{base_path}.value",
                    "message": f"{feat}에 {val}을(를) 더하면 최소값 {new_val_min}이(가) 허용된 최소값 {mn}보다 작아집니다."
                }) 
        elif op == "scale":
            if val <= 0:
                errors.append({
                    "code": "OUT_OF_RANGE",
                    "path": f"{base_path}.value",
                    "message": f"{feat}에 대한 scale 값은 0보다 커야 합니다."
                }) 

    return (len(errors) == 0), errors
