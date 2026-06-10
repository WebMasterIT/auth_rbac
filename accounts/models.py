import uuid
from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class User(models.Model):
    """Custom user. Not based on Django's auth.User. Password hashing reuses
    Django's PBKDF2 hashers (a crypto primitive), but identity, login, tokens
    and permissions are all implemented by this project."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150, blank=True)
    middle_name = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)   # soft delete -> False
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.email

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password_hash)

    def has_perm(self, resource, action):
        """True if any of the user's roles grants (resource, action)."""
        from access.models import Permission
        return Permission.objects.filter(
            role_links__role__user_links__user=self,
            resource=resource,
            action=action,
        ).exists()

    @property
    def is_admin(self):
        return self.has_perm("rbac", "manage")


class TokenBlacklist(models.Model):
    """Revoked refresh-token ids (jti). Enables real logout on a JWT system."""
    jti = models.UUIDField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="revoked_tokens")
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "token_blacklist"
