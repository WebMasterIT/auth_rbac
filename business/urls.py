from django.urls import path
from .views import DocumentView, ReportView

urlpatterns = [
    path("documents", DocumentView.as_view()),
    path("reports", ReportView.as_view()),
]
