from rest_framework.permissions import BasePermission


def _is_authed(request):
    return getattr(request.user, "id", None) is not None


class IsAuthenticated(BasePermission):
    def has_permission(self, request, view):
        return _is_authed(request)


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return _is_authed(request) and request.user.has_perm("rbac", "manage")


class HasResourcePermission(BasePermission):
    """Проверяет пару (ресурс, действие), объявленную во view"""
    def has_permission(self, request, view):
        if not _is_authed(request):
            return False  #  401
        resource = getattr(view, "required_resource", None)
        action = view.get_required_action(request)
        if resource is None or action is None:
            return False
        return request.user.has_perm(resource, action)  # True - доступ, False - 403
