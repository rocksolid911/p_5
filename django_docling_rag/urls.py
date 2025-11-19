"""URL routing for Django Docling RAG API."""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import DocumentViewSet, RAGQueryViewSet, QuerySessionViewSet

# Create router and register viewsets
router = DefaultRouter()
router.register(r"documents", DocumentViewSet, basename="document")
router.register(r"queries", QuerySessionViewSet, basename="query-session")

app_name = "django_docling_rag"

urlpatterns = [
    # RAG query endpoint (separate from router for better clarity)
    path("query/", RAGQueryViewSet.as_view({"post": "create"}), name="rag-query"),
    # Include router URLs
    path("", include(router.urls)),
]
