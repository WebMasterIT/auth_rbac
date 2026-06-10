"""Mock business objects. No DB tables here on purpose: the views simply
return fake data IF the user is allowed, otherwise the permission layer
produces 401 (not logged in) or 403 (logged in but not allowed)."""
from rest_framework.views import APIView
from rest_framework.response import Response

from access.permissions import HasResourcePermission

ACTION_MAP = {"GET": "read", "POST": "create", "PUT": "update",
              "PATCH": "update", "DELETE": "delete"}


class ResourceActionMixin:
    permission_classes = [HasResourcePermission]

    def get_required_action(self, request):
        return ACTION_MAP.get(request.method)


class DocumentView(ResourceActionMixin, APIView):
    required_resource = "documents"

    def get(self, request):
        return Response({"resource": "documents", "items": [
            {"id": 1, "title": "Quarterly report"},
            {"id": 2, "title": "Onboarding guide"},
        ]})

    def post(self, request):
        return Response({"resource": "documents", "created": True, "echo": request.data},
                        status=201)

    def delete(self, request):
        return Response({"resource": "documents", "deleted": True})


class ReportView(ResourceActionMixin, APIView):
    required_resource = "reports"

    def get(self, request):
        return Response({"resource": "reports", "items": [
            {"id": 10, "name": "Sales 2026 Q1"},
        ]})

    def post(self, request):
        return Response({"resource": "reports", "created": True}, status=201)
