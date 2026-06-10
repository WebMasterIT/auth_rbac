from django.urls import path, include

urlpatterns = [
    path("api/auth/", include("accounts.urls")),
    path("api/admin/", include("access.urls")),
    path("api/", include("business.urls")),
]
