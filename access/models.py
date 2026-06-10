from django.db import models


class Role(models.Model):
    name = models.CharField(max_length=64, unique=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "roles"

    def __str__(self):
        return self.name


class Permission(models.Model):
    """A single right = (resource, action). E.g. ('documents', 'read')."""
    resource = models.CharField(max_length=64)
    action = models.CharField(max_length=32)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "permissions"
        unique_together = ("resource", "action")

    def __str__(self):
        return f"{self.resource}:{self.action}"


class RolePermission(models.Model):
    """Explicit join table Role <-> Permission."""
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="permission_links")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="role_links")

    class Meta:
        db_table = "role_permissions"
        unique_together = ("role", "permission")


class UserRole(models.Model):
    """Explicit join table User <-> Role."""
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="role_links")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_links")

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role")
