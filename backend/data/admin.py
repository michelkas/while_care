from django.contrib import admin
from .models import StudentRecord, VitalSign, TransferedStudent, MedicalHistory, Consultation, Prescription

class VitalSignInline(admin.StackedInline):
    model = VitalSign
    list_display = ('temperature', 'heart_rate', 'oxygen_saturation', 'blood_saturation', 'pulse', 'respiration_rate')
    extra = 0

class TransferedStudentInline(admin.StackedInline):
    model = TransferedStudent
    list_display = ('transfer_date', 'reason', 'receiving_institution')
    extra = 0

class MedicalHistoryInline(admin.StackedInline):
    model = MedicalHistory
    list_display = ('chronic_deseases', 'allergies', 'long_term_treatment', 'lifestyle_habits')
    extra = 0
 
class ConsultationInline(admin.StackedInline):
    model = Consultation
    fields = ('reason_for_consultation', 'diagnosis')
    exclude = ['user']
    extra = 0

    def get_user(self, obj):
        """Affiche l'utilisateur responsable de la consultation."""
        return obj.user if obj.user else "-"
    get_user.short_description = "Utilisateur"


    
class PrescriptionInline(admin.StackedInline):
    model = Prescription
    list_display = ('medication_name', 'dosage', 'frequency', 'duration')
    extra = 0

@admin.register(StudentRecord)
class StudentRecordAdmin(admin.ModelAdmin):
    model = StudentRecord
    inlines = [MedicalHistoryInline, VitalSignInline, ConsultationInline, TransferedStudentInline]

    def save_formset(self, request, form, formset, change):
        """Intercepte la sauvegarde des inlines pour renseigner `user` automatiquement."""
        instances = formset.save(commit=False)
        for inst in instances:
            if isinstance(inst, Consultation) and not inst.user:
                inst.user = request.user  # type: ignore
            inst.save()
        # sauvegarde des m2m éventuels
        formset.save_m2m()

@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    model = Consultation
    liste_display = ('student', 'get_user', 'date_recorded')
    exclude = ['user']
    inlines = [PrescriptionInline]

    def save_model(self, request, obj, form, change):
        if not obj.user:
            obj.user = request.user  # type: ignore
        super().save_model(request, obj, form, change)
    
