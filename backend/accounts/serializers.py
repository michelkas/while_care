from rest_framework import serializers # type: ignore
from django.contrib.auth.models import User # type: ignore
from .models import Profiles

class ProfileSerializer(serializers.ModelSerializer):
    """
    Serializer pour le modèle Profile.
    """
    class Meta:
        model = Profiles
        exclude = ['user']

class UserSerializer(serializers.ModelSerializer):
    """
    Serializer pour le modèle User avec le profil associé.
    """
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'profile']


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer un User en s'assurant que le mot de passe est hashé.

    - `password` est en `write_only`
    - crée aussi une `Profile` vide associée
    """
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        # create an empty profile for the user
        Profiles.objects.create(user=user)
        return user

    