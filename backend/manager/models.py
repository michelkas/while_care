from django.db import models
from phonenumber_field.modelfields import PhoneNumberField
from django.contrib.auth.models import User
    


class Staff(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    email = models.EmailField(unique=True)
    sexe = models.CharField(max_length=10, choices=[(' Male', 'Masculin'), ('Female', 'Féminin')])
    contact = PhoneNumberField(region='CD', null=True, blank=True, unique=True, help_text="Contact📞")  # type: ignore
    speciality = models.CharField("Specialité", max_length=100, null=True, blank=True)

    class Meta:
        managed = True
        verbose_name = 'Fonctionnaire'
        verbose_name_plural = 'Fonctionnaire'

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    


    
    