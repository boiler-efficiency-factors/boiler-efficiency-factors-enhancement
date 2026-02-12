from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from datetime import timedelta
from django.utils.dateparse import parse_datetime
from rest_framework.permissions import AllowAny
import logging

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiResponse


from .serializers import (
    WhatIfValidateRequestSerializer,
    WhatIfValidateResponseSerializer,
    WhatIfPredictRequestSerializer
)

from .services.utils.data import load_period_df
from .services.utils.load_spec import load_spec
from .services.validate import validate_changes
from .services.apply_changes import apply_changes
from .services.aggregate_series import aggregate_series
from workspace.ml_pipelines.utils.load import load
from .services.predict import predict_with_model

@csrf_exempt
def ping(request):
    return JsonResponse({"ok": True, "service": "whatif"})


class WhatIfValidateView(APIView):
    permission_classes = [AllowAny]
    @extend_schema(
        summary="What-if 입력 검증(프론트 UX용)",
        request=WhatIfValidateRequestSerializer,
        responses={
            200: WhatIfValidateResponseSerializer,
            400: OpenApiResponse(description="Bad Request"),
            404: OpenApiResponse(description="Not Found (spec/model not found)"),
        }
    )
    def post(self, request):
        req = WhatIfValidateRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)

        whatif_model_id = req.validated_data["whatif_model_id"]
        changes = req.validated_data["changes"]

        try:
            spec = load_spec()
        except FileNotFoundError:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Model spec not found", "details": {"whatif_model_id": whatif_model_id}}},
                status=status.HTTP_404_NOT_FOUND,
            )

        valid, errors = validate_changes(spec, changes)
        return Response({"valid": valid, "errors": errors}, status=status.HTTP_200_OK)

class WhatIfPredictView(APIView):
    permission_classes = [AllowAny]
    @extend_schema(
        summary="효율 변화(What-if) 예측 실행",
        request=WhatIfPredictRequestSerializer,
        responses={
            200: OpenApiResponse(description="OK"),
            400: OpenApiResponse(description="Bad Request"),
            404: OpenApiResponse(description="Not Found"),
            422: OpenApiResponse(description="Unprocessable Entity"),
        }
    )
    def post(self, request):
        req = WhatIfPredictRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)

        vd = req.validated_data
        whatif_model_id = vd["whatif_model_id"]
        period = vd["period"]
        changes = vd["changes"]
        options = vd.get("options") or {}
        bucket = options.get("bucket", "1h")
        return_series = options.get("return_series", True)

        # 1) spec 로드
        try:
            spec = load_spec()
        except FileNotFoundError:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Model spec not found", "details": {"whatif_model_id": whatif_model_id}}},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 2) changes 의미 검증(서버 최종 방어)
        valid, errors = validate_changes(spec, changes)
        if not valid:
            return Response(
                {"error": {"code": "VALIDATION_ERROR", "message": "Invalid changes", "details": {"errors": errors}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        start_dt = period["start"]
        end_dt = period["end"]
        if start_dt >= end_dt:
            return Response(
                {"error": {"code": "VALIDATION_ERROR", "message": "period.start must be < period.end", "details": {"path": "period"}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 3) 데이터 로드 (CSV → df)
        df = load_period_df(start_dt, end_dt)
        if df.empty:
            return Response(
                {"error": {"code": "NO_DATA", "message": "No data in selected period", "details": {"period": {"start": start_dt.isoformat(), "end": end_dt.isoformat()}}}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        # 4) baseline 예측
        if "효율(순간)" not in df.columns:
            return Response(
                {
                    "error": {
                        "code": "BASELINE_NOT_FOUND",
                        "message": "효율(순간) 컬럼이 데이터에 존재하지 않습니다.",
                        "details": {},
                    }
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        baseline = df["효율(순간)"].to_numpy()

        # 5) changes 적용 + changed 예측
        changed_df = df.copy()
        changed_df, warnings = apply_changes(changed_df, spec, changes)

        try:
            changed_pred = predict_with_model(whatif_model_id, changed_df)
            
        except NotImplementedError as e:
            return Response(
                {"error": {"code": "NOT_IMPLEMENTED", "message": str(e), "details": {}}},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        # 6) summary
        baseline_mean = float(baseline.mean())
        changed_mean = float(changed_pred.mean())
        mean_delta = float(changed_mean - baseline_mean)
        percent_change = float((mean_delta / baseline_mean) * 100.0) if baseline_mean != 0 else 0.0

        # 7) series (옵션)
        series = None
        if return_series:
            series = aggregate_series(df["ts"], baseline, changed_pred, bucket=bucket)

        resp = {
            "meta": {
                "whatif_model_id": whatif_model_id,
                "period": {"start": start_dt.isoformat(), "end": end_dt.isoformat()},
                "row_count": int(len(df)),
                "bucket": bucket,
            },
            "summary": {
                "baseline_mean": baseline_mean,
                "changed_mean": changed_mean,
                "mean_delta": mean_delta,
                "percent_change": percent_change,
            },
            "series": series,
            "warnings": warnings,
        }
        return Response(resp, status=status.HTTP_200_OK)