from django.shortcuts import render
from rest_framework import viewsets, permissions
from .models import Staff
from .serializers import StaffSerializer


class StaffViewSet(viewsets.ModelViewSet):
	"""Expose les ressources Staff au frontend (CRUD)."""
	queryset = Staff.objects.all()
	serializer_class = StaffSerializer
	permission_classes = [permissions.IsAuthenticated]

