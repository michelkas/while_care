from rest_framework import serializers
from .models import Staff

class StaffSerializer(serializers.ModelSerializer):
    """
    Serializer pour le modèle Staff.
    """
    class Meta:
        model = Staff
        fields = ['id', 'user', 'first_name', 'last_name', 'email', 'sexe', 'contact', 'speciality']