import jwt
from datetime import datetime, timezone
from django.conf import settings
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from access.permissions import IsAuthenticated
from .models import User, TokenBlacklist
from .serializers import (UserSerializer, RegisterSerializer,
                          LoginSerializer, RefreshSerializer)
from .tokens import issue_pair, make_access_token, decode_token


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = s.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            user = User.objects.get(email__iexact=s.validated_data["email"])
        except User.DoesNotExist:
            user = None
        if user is None or not user.is_active or not user.check_password(s.validated_data["password"]):
            return Response({"detail": "Invalid credentials."},
                            status=status.HTTP_401_UNAUTHORIZED)
        return Response(issue_pair(user), status=status.HTTP_200_OK)


class RefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        s = RefreshSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            payload = decode_token(s.validated_data["refresh"])
        except jwt.InvalidTokenError:
            return Response({"detail": "Invalid token."}, status=401)
        if payload.get("type") != "refresh":
            return Response({"detail": "Wrong token type."}, status=401)
        if TokenBlacklist.objects.filter(jti=payload.get("jti")).exists():
            return Response({"detail": "Token revoked."}, status=401)
        try:
            user = User.objects.get(id=payload["sub"], is_active=True)
        except (User.DoesNotExist, ValueError, KeyError):
            return Response({"detail": "User not found."}, status=401)
        return Response({"access": make_access_token(user)})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = RefreshSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            payload = decode_token(s.validated_data["refresh"])
        except jwt.InvalidTokenError:
            return Response({"detail": "Invalid token."}, status=400)
        if payload.get("type") != "refresh":
            return Response({"detail": "Provide a refresh token."}, status=400)
        TokenBlacklist.objects.get_or_create(
            jti=payload["jti"],
            defaults={
                "user": request.user,
                "expires_at": datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
            },
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        s = UserSerializer(request.user, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)

    def delete(self, request):
        # Soft delete: account stays in DB, but can no longer log in.
        user = request.user
        user.is_active = False
        user.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)
