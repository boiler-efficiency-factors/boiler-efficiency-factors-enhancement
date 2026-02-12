from django.urls import path
from .views import ping, WhatIfPredictView, WhatIfValidateView

urlpatterns = [
    path("ping/", ping),

    # 효율 변화 예측 실행 
    # URL: POST /api/home/whatif/predict/
    path("home/whatif/predict/", WhatIfPredictView.as_view(), name="whatif-predict"),

    # What-if 입력 검증(프론트 UX용)
    # URL: POST /api/home/whatif/validate/
    path("home/whatif/validate/", WhatIfValidateView.as_view(), name="whatif-validate"),
]

