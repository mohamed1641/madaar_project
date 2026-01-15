from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView
from .views import PdfUploadView

urlpatterns = [
    # POST /api/v1/auth/login/  -> {access, refresh}
    path("auth/login/", TokenObtainPairView.as_view(), name="auth-login"),
    path("pdf/upload/", PdfUploadView.as_view(), name="pdf-upload"),
]
