import jwt
from rest_framework import authentication, exceptions
from .tokens import decode_token
from .models import User, TokenBlacklist


class JWTAuthentication(authentication.BaseAuthentication):
    """Читает 'Authorization: Bearer <access_token>', проверяет токен и кладёт наш объект User в request.user."""
    keyword = "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).split()
        if not header or header[0].lower() != self.keyword.lower().encode():
            return None
        if len(header) != 2: 
            raise exceptions.AuthenticationFailed("Некорректный заголовок Authorization.")

        try:
            payload = decode_token(header[1].decode())
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed("Срок действия токена истёк.")
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed("Недействительный токен.")

        if payload.get("type") != "access":
            raise exceptions.AuthenticationFailed("Неверный тип токена.")
        if TokenBlacklist.objects.filter(jti=payload.get("jti")).exists():
            raise exceptions.AuthenticationFailed("Токен отозван.")

        try:
            user = User.objects.get(id=payload["sub"], is_active=True)
        except (User.DoesNotExist, ValueError, KeyError):
            raise exceptions.AuthenticationFailed("Пользователь не найден или неактивен.")

        return (user, None)

    def authenticate_header(self, request): 
        return self.keyword
