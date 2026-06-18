import uuid
from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class User(models.Model):
    """Собственный пользователь. Не наследует встроенный Django auth.User. Для хеширования пароля используются хешеры Django (PBKDF2).Личность, логин, токены и права реализованы самостоятельно"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150, blank=True)
    middle_name = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)    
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
        """True, если хотя бы одна роль пользователя даёт право (resource, action)"""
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
    jti = models.UUIDField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="revoked_tokens")
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "token_blacklist"
