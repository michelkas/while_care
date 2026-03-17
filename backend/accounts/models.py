from django.db import models
from django.contrib.auth.models import User
from manager.models import Staff     # type: ignore

class Profiles(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    staff= models.OneToOneField(Staff, on_delete=models.CASCADE, null=True, blank=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatar/', default='avatar/default.jpg', blank=True)

    class Meta:
        db_table = 'profile'
        verbose_name = 'profile'
        verbose_name_plural = 'profiles'

    def __str__(self):
        return f"Profile  {self.user.username}"
