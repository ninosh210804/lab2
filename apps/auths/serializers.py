from typing import Any

from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers

from apps.auths.constants import EMAIL_TAKEN_MESSAGE, INVALID_CREDENTIALS_MESSAGE
from apps.blog.models import User


class UserSerializer(serializers.ModelSerializer):
    """The user's data in every answer."""

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name")
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "password")
        read_only_fields = ("id",)
        extra_kwargs = {
            "password": {"write_only": True, "trim_whitespace": False},
            # The built-in check compares the email as the client sent it.
            # validate_email() does it after .lower().
            "email": {"validators": []},
        }

    def validate_email(self, value: str) -> str:
        email = value.lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        # A user that is not saved lets the similarity validator compare the
        # password with the email and the names.
        user = User(**{key: value for key, value in attrs.items() if key != "password"})
        try:
            validate_password(attrs["password"], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)})
        return attrs

    def create(self, validated_data: dict[str, Any]) -> User:
        try:
            # One INSERT, the password is hashed.
            return User.objects.create_user(**validated_data)
        except IntegrityError:  # the same email was registered a moment ago
            raise serializers.ValidationError({"email": [EMAIL_TAKEN_MESSAGE]})


class LoginSerializer(serializers.Serializer):
    # A CharField, not an EmailField: any wrong email gets the same message.
    email = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        password = attrs["password"]
        user = User.objects.filter(email__iexact=attrs["email"]).first()
        if user is None:
            make_password(password)  # as slow as a real check: no timing hint
            raise serializers.ValidationError(INVALID_CREDENTIALS_MESSAGE)
        # check_password() is True for an inactive user too.
        if not user.check_password(password) or not user.is_active:
            raise serializers.ValidationError(INVALID_CREDENTIALS_MESSAGE)
        attrs["user"] = user
        return attrs


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Only these fields can be changed. An ``email`` in the request is ignored."""

    class Meta:
        model = User
        fields = ("first_name", "last_name")
