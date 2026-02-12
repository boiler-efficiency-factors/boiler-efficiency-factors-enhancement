from rest_framework import serializers

class PeriodSerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()

class ChangeItemSerializer(serializers.Serializer):
    feature = serializers.CharField()
    op = serializers.ChoiceField(choices=["set", "delta", "scale"])
    value = serializers.FloatField()

class PredictOptionsSerializer(serializers.Serializer):
    bucket = serializers.ChoiceField(
        choices=["raw", "1h", "1d"],
        required=False,
        default="1h"
    )
    return_series = serializers.BooleanField(required=False, default=True)

class WhatIfValidateRequestSerializer(serializers.Serializer):
    whatif_model_id = serializers.CharField()
    changes = ChangeItemSerializer(many=True, min_length=1)

class ValidateErrorItemSerializer(serializers.Serializer):
    code = serializers.CharField()
    path = serializers.CharField()
    message = serializers.CharField()

class WhatIfValidateResponseSerializer(serializers.Serializer):
    valid = serializers.BooleanField()
    errors = ValidateErrorItemSerializer(many=True)

class WhatIfPredictRequestSerializer(serializers.Serializer):
    whatif_model_id = serializers.CharField()
    period = PeriodSerializer()
    changes = ChangeItemSerializer(many=True, min_length=1)
    options = PredictOptionsSerializer(required=False)

class WarningItemSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()

class WhatIfPredictResponseSerializer(serializers.Serializer):
    meta = serializers.DictField()
    summary = serializers.DictField()
    series = serializers.ListField(required=False, allow_null=True)
    warnings = WarningItemSerializer(many=True, required=False)