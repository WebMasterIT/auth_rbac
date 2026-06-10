from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView

from accounts.models import User
from .models import Role, Permission, RolePermission, UserRole
from .serializers import RoleSerializer, PermissionSerializer
from .permissions import IsAdmin


# ---- read & change the rules themselves (admin only) ----

class RoleListCreate(ListCreateAPIView):
    permission_classes = [IsAdmin]
    queryset = Role.objects.all()
    serializer_class = RoleSerializer


class RoleDetail(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdmin]
    queryset = Role.objects.all()
    serializer_class = RoleSerializer


class PermissionListCreate(ListCreateAPIView):
    permission_classes = [IsAdmin]
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer


class PermissionDetail(RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdmin]
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer


# ---- assignments ----

class RolePermissions(APIView):
    """Grant / revoke a permission for a role."""
    permission_classes = [IsAdmin]

    def post(self, request, role_id):
        role = Role.objects.get(pk=role_id)
        perm = Permission.objects.get(pk=request.data["permission_id"])
        RolePermission.objects.get_or_create(role=role, permission=perm)
        return Response(RoleSerializer(role).data, status=status.HTTP_201_CREATED)

    def delete(self, request, role_id):
        RolePermission.objects.filter(
            role_id=role_id, permission_id=request.data["permission_id"]
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserRoles(APIView):
    """Assign / revoke a role for a user, and read a user's effective rights."""
    permission_classes = [IsAdmin]

    def get(self, request, user_id):
        user = User.objects.get(pk=user_id)
        perms = Permission.objects.filter(
            role_links__role__user_links__user=user
        ).distinct()
        return Response({
            "user_id": str(user.id),
            "roles": [link.role.name for link in user.role_links.select_related("role")],
            "permissions": [str(p) for p in perms],
        })

    def post(self, request, user_id):
        user = User.objects.get(pk=user_id)
        role = Role.objects.get(pk=request.data["role_id"])
        UserRole.objects.get_or_create(user=user, role=role)
        return Response({"detail": "role assigned"}, status=status.HTTP_201_CREATED)

    def delete(self, request, user_id):
        UserRole.objects.filter(
            user_id=user_id, role_id=request.data["role_id"]
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
