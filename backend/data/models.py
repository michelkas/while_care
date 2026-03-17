from django.db import models
from phonenumber_field.modelfields import PhoneNumberField # type: ignore
from django.contrib.auth.models import User

class StudentRecord(models.Model):
    """
    Modèle représentant un dossier étudiant.
    """
    #info student
    name = models.CharField("Nom", max_length=100)
    first_name = models.CharField("Prénom", max_length=100)
    last_name = models.CharField("Nom de famille", max_length=100)
    matricule = models.CharField("Matricule", max_length=50, unique=True)
    contact = PhoneNumberField("Contact📞", region='CD', null=True, blank=True, unique=True) # type: ignore
    adress = models.CharField("Adresse", max_length=255)
    #info tuteur
    tutor = models.CharField("Tuteur", max_length=100)
    tutor_contact = PhoneNumberField("Contact du tuteur📞", region='CD', null=True, blank=True, unique=True) # pyright: ignore[reportCallIssue]
    tutor_adress = models.CharField("Adresse du tuteur", max_length=255)
    transfered = models.BooleanField("Transféré", default=False)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        verbose_name = 'Dossier Étudiant'
        verbose_name_plural = 'Dossiers Étudiants'

    def __str__(self):
        return f"{self.name} - {self.matricule}"

    def registered_date(self):
        if self.registered_at:
            return self.registered_at.strftime("%d %m %Y") #format jour mois année ex. 25 décembre 2023 %d/%m/%Y %H:%M
        return "date inconnue"
    
class VitalSign(models.Model):
    """
    Modèle représentant les signes vitaux d'un étudiant.
    """
    student = models.ForeignKey(StudentRecord, on_delete=models.CASCADE, related_name='vital_signs', null=True)
    temperature = models.DecimalField("Température (°C)", max_digits=4, decimal_places=1, blank=True, null=True)
    heart_rate = models.IntegerField("Fréquence cardiaque (bpm)", blank=True, null=True)
    oxygen_saturation = models.IntegerField("Saturation en oxygène (%)", blank=True, null=True)
    blood_pressure = models.CharField("Tension artérielle (mmHg)", max_length=7, blank=True, null=True)  # Ex: "120/80"
    pulse = models.IntegerField("Pouls (bpm)", blank=True, null=True)
    respiration_rate = models.IntegerField("Fréquence respiratoire (respirations/min)", blank=True, null=True)
    date_recorded = models.DateTimeField(auto_now_add=True, blank=True)
    
    class Meta:
        managed = True
        verbose_name = 'Signe Vital'
        verbose_name_plural = 'Signes Vitaux'

    def __str__(self):
        student_name = getattr(self.student, 'name', 'inconnu') if self.student else 'inconnu'
        date = self.date_recorded.strftime('%d/%m/%Y') if self.date_recorded else 'date inconnue'
        return f"Signe Vital de {student_name} le {date}"

    def recorded_date(self):
        if self.date_recorded:
            return self.date_recorded.strftime("%d %m %Y %H:%M") #format jour mois année heure:minute ex. 25 décembre 2023 14:30
        return "date inconnue"
    
class TransferedStudent(models.Model):
    """
    Modèle représentant un étudiant transféré.
    """
    student = models.OneToOneField(StudentRecord, on_delete=models.CASCADE, related_name='transfer_info', null=True)
    transfer_date = models.DateTimeField(auto_now_add=True)
    reason = models.TextField("Raison du Transfert",null=True)
    receiving_institution = models.CharField("Établissement Receveur", max_length=255, null=True)

    class Meta:
        managed = True
        verbose_name = 'Étudiant Transféré'
        verbose_name_plural = 'Étudiants Transférés'

class MedicalHistory(models.Model):
    """
    Modèle représentant les antécédents médicaux d'un étudiant.
    """
    student = models.ForeignKey(StudentRecord, on_delete=models.CASCADE, related_name='medical_histories', null=True)
    chronic_diseases = models.TextField("Maladies Chroniques", blank=True, null=True)
    allergies = models.TextField("Allergies", blank=True, null=True)
    long_term_treatments = models.TextField("Traitements à Long Terme", blank=True, null=True)
    lifestyle_habits = models.TextField("Habitudes de Vie", blank=True, null=True)
    date_recorded = models.DateTimeField(auto_now_add=True)
    

    class Meta:
        managed = True
        verbose_name = 'Antécédent Médical'
        verbose_name_plural = 'Antécédents Médicaux'

    def __str__(self):
        student_name = getattr(self.student, 'name', 'inconnu') if self.student else 'inconnu'
        date = self.date_recorded.strftime('%d/%m/%Y') if self.date_recorded else 'date inconnue'
        return f"Antécédent Médical de {student_name} le {date}"
    
    def recorded_date(self):
        if self.date_recorded:
            return self.date_recorded.strftime("%d %m %Y  %H:%M") #format jour mois année heure:minute ex. 25 décembre 2023 14:30
        return "date inconnue"

#la consultation a partir d'ici

class Consultation(models.Model):
    """
    Modèle représentant une consultation médicale d'un étudiant.
    """
    student = models.ForeignKey(StudentRecord, on_delete=models.CASCADE, related_name='consultations', null=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consultations', null=True)
    reason_for_consultation = models.TextField("Raison de la Consultation", null=True)
    diagnosis = models.TextField("Diagnostic", blank=True, null=True)
    date_recorded = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        verbose_name = 'Consultation'
        verbose_name_plural = 'Consultations'

    def __str__(self):
        student_name = getattr(self.student, 'name', 'inconnu') if self.student else 'inconnu'
        if self.user:
            first_name = self.user.first_name or ''
            last_name = self.user.last_name or ''
            user_name = f"{first_name} {last_name}".strip()
            if not user_name:
                user_name = self.user.username
        else:
            user_name = 'inconnu'
        date = self.date_recorded.strftime('%d/%m/%Y %H:%M') if self.date_recorded else 'date inconnue'
        return f"Consultation de {student_name} par {user_name} le {date}"
  
    def save(self, *args, **kwargs):
        """Remplit automatiquement le user depuis l'utilisateur connecté s'il n'est pas défini."""
        if not self.user:
            from accounts.utils import get_current_user
            current_user = get_current_user()
            if current_user:
                self.user = current_user
        super().save(*args, **kwargs)

    def consultation_date_formatted(self):
        if self.date_recorded:
            return self.date_recorded.strftime("%d %m %Y %H:%M") #format jour mois année heure:minute ex. 25 décembre 2023 14:30
        return "date inconnue"
    
class Prescription(models.Model):
    """
    Modèle représentant une prescription médicale.
    """
    consultation = models.ForeignKey(Consultation, on_delete=models.CASCADE, related_name='prescriptions', null=True)
    medication_name = models.CharField("Nom du Médicament", max_length=100, null=True)
    dosage = models.CharField("Dosage", max_length=100, null=True)
    frequency = models.CharField("Fréquence", max_length=100, null=True)
    duration = models.CharField("Durée", max_length=100, null=True)
    date_recorded = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        verbose_name = 'Prescription'
        verbose_name_plural = 'Prescriptions'

    def prescription_date_formatted(self):
        if self.date_recorded:
            return self.date_recorded.strftime("%d %m %Y %H:%M") #format jour mois année heure:minute ex. 25 décembre 2023 14:30
        return "date inconnue"    

    def __str__(self):
        student_name = getattr(getattr(self.consultation, 'student', None), 'name', 'inconnu') if self.consultation else 'inconnu'
        med = self.medication_name or 'médicament inconnu'
        return f"Prescription de {med} pour {student_name}"