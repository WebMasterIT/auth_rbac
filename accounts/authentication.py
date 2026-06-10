import jwt
from rest_framework import authentication, exceptions
from .tokens import decode_token
from .models import User, TokenBlacklist


class JWTAuthentication(authentication.BaseAuthentication):
    """Reads 'Authorization: Bearer <access_token>', validates it,
    and puts our User instance into request.user."""
    keyword = "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).split()
        if not header or header[0].lower() != self.keyword.lower().encode():
            return None  # no credentials -> request stays anonymous
        if len(header) != 2:
            raise exceptions.AuthenticationFailed("Invalid Authorization header.")

        try:
            payload = decode_token(header[1].decode())
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed("Token expired.")
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed("Invalid token.")

        if payload.get("type") != "access":
            raise exceptions.AuthenticationFailed("Wrong token type.")
        if TokenBlacklist.objects.filter(jti=payload.get("jti")).exists():
            raise exceptions.AuthenticationFailed("Token revoked.")

        try:
            user = User.objects.get(id=payload["sub"], is_active=True)
        except (User.DoesNotExist, ValueError, KeyError):
            raise exceptions.AuthenticationFailed("User not found or inactive.")

        return (user, None)

    def authenticate_header(self, request):
        # Without this DRF returns 403 instead of 401 for missing/bad tokens.
        return self.keyword
