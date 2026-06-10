from rest_framework.permissions import BasePermission


def _is_authed(request):
    return getattr(request.user, "id", None) is not None


class IsAuthenticated(BasePermission):
    """Just requires a logged-in user. request.user is None when anonymous,
    so DRF turns a denial here into 401 (not 403)."""
    def has_permission(self, request, view):
        return _is_authed(request)


class IsAdmin(BasePermission):
    """Requires the (rbac, manage) right."""
    def has_permission(self, request, view):
        return _is_authed(request) and request.user.has_perm("rbac", "manage")


class HasResourcePermission(BasePermission):
    """Checks the (resource, action) pair the view declares.

    A view using this must define:
        required_resource = "documents"
    and a method get_required_action(request) -> str (see ResourceActionMixin).
    """
    def has_permission(self, request, view):
        if not _is_authed(request):
            return False  # -> 401
        resource = getattr(view, "required_resource", None)
        action = view.get_required_action(request)
        if resource is None or action is None:
            return False
        return request.user.has_perm(resource, action)  # True -> allow, False -> 403
