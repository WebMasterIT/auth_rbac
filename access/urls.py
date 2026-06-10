from django.urls import path
from .views import (RoleListCreate, RoleDetail, PermissionListCreate,
                    PermissionDetail, RolePermissions, UserRoles)

urlpatterns = [
    path("roles", RoleListCreate.as_view()),
    path("roles/<int:pk>", RoleDetail.as_view()),
    path("roles/<int:role_id>/permissions", RolePermissions.as_view()),
    path("permissions", PermissionListCreate.as_view()),
    path("permissions/<int:pk>", PermissionDetail.as_view()),
    path("users/<uuid:user_id>/roles", UserRoles.as_view()),
]
