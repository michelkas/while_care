#===================================================
# Fichier : data/views.py
# Description : Vues API pour gérer les dossiers médicaux des étudiants
#
# Cette application expose une API REST complète pour:
#   1. Accéder aux dossiers estudiants (StudentRecord)
#   2. Enregistrer et consulter les signes vitaux (VitalSign)
#   3. Gérer les antécédents médicaux (MedicalHistory)
#   4. Suivre les consultations médicales (Consultation)
#   5. Gérer les prescriptions (Prescription)
#   6. Gérer les transferts d'étudiants (TransferedStudent)
#
# AUTHENTIFICATION:
#   Toutes les endpoints requièrent une authentification JWT via cookie.
#   Le token d'accès est valide 1 jour (voir settings.SIMPLE_JWT.ACCESS_TOKEN_LIFETIME).
#   Au frontend: utiliser fetch/axios avec credentials: 'include' pour inclure les cookies.
#
# DOCUMENTATION DES ENDPOINTS:
#   - GET    /api/data/                           → index (liste complète: students + vitals)
#   - GET    /api/data/students/                  → liste tous les dossiers estudiantins
#   - POST   /api/data/students/                  → créer un nouveau dossier
#   - GET    /api/data/students/{id}/             → détails d'un dossier
#   - PUT    /api/data/students/{id}/             → mettre à jour un dossier
#   - DELETE /api/data/students/{id}/             → supprimer un dossier
#   - GET    /api/data/consultations/             → liste des consultations
#   - GET    /api/data/vital-signs/               → liste des signes vitaux
#   - GET    /api/data/medical-histories/         → antécédents médicaux
#   - GET    /api/data/prescriptions/             → prescriptions
#   - GET    /api/data/transfered-students/       → transferts d'étudiants
#
# FILTRAGE ET RECHERCHE:
#   Les endpoints supportent:
#   - ?search=...      : recherche textuelle (champs spécifiques)
#   - ?ordering=...    : tri par champ(s)
#   - ?page=N          : pagination (20 items par page par défaut)
#   Exemples:
#     GET /api/data/students/?search=Alice
#     GET /api/data/students/?ordering=-date_created&page=1
#     GET /api/data/consultations/?search=Alice&ordering=date
#===================================================

# Importations nécessaires pour rest_framework
from rest_framework import viewsets, permissions
from rest_framework.response import Response
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.reverse import reverse
from django.db.models import Prefetch
from rest_framework import filters

# importation des modèles et serializers
from .models import StudentRecord, VitalSign, TransferedStudent, MedicalHistory, Consultation, Prescription
from .serializers import (
    StudentRecordSerializer,
    ConsultationSerializer,
    VitalSignSerializer,
    MedicalHistorySerializer,
    TransferedStudentSerializer,
    PrescriptionSerializer,
)
 
class IndexViewset(viewsets.ViewSet):
    """
    Index générale de l'API data (dossiers + signes vitaux).
    
    GET /api/data/
    ──────────────
    Retourne une snapshot complète des étudiants et signes vitaux, avec relations pré-chargées.
    
    Réponse JSON:
    {
      "studentRecord": [
        {
          "id": 1,
          "name": "Alice",
          "student_id": "STU001",
          "date_of_birth": "2005-01-15",
          "contact_number": "0612345678",
          "email": "michel@example.com",
          "address": "123 Rue de la Paix",
          "blood_type": "O+",
          "allergies": "Pénicilline",
          "vital_signs": [...],
          "medical_histories": [...],
          "consultations": [...]
        },
        ...
      ],
      "vitalSign": [
        {
          "id": 1,
          "student": 1,
          "temperature": 37.2,
          "heart_rate": 72,
          "blood_pressure": "120/80",
          "respiratory_rate": 16,
          "oxygen_saturation": 98.0,
          "timestamp": "2026-01-28T10:30:00Z"
        },
        ...
      ]
    }
    
    Utilité: Page d'accueil / dashboard principal (affiche tout en une seule requête).
    Note: Optimisée avec prefetch_related pour éviter les requêtes N+1.
    """
    def list(self, request):
        # Précharger les relations pour éviter les requêtes N+1 côté frontend.
        # - précharger les signes vitaux, antécédents et consultations (avec staff et prescriptions)
        consultations_prefetch = Prefetch(
            'consultations',
            queryset=Consultation.objects.select_related('user').prefetch_related('prescriptions')
        )

        student_qs = StudentRecord.objects.all().prefetch_related('vital_signs', 'medical_histories', consultations_prefetch)
        vital_qs = VitalSign.objects.select_related('student').all()

        return Response({
            "studentRecord": StudentRecordSerializer(student_qs, many=True).data,
            "vitalSign": VitalSignSerializer(vital_qs, many=True).data,
        })

class StudentRecordViewSet(viewsets.ModelViewSet):
    """
    ViewSet complet pour les dossiers étudiants (CRUD + recherche/tri).
    
    ENDPOINTS:
    ──────────
    GET    /api/data/students/              → liste paginée (20 par défaut)
    POST   /api/data/students/              → créer un dossier
    GET    /api/data/students/{id}/         → détails
    PUT    /api/data/students/{id}/         → mise à jour complète
    PATCH  /api/data/students/{id}/         → mise à jour partielle
    DELETE /api/data/students/{id}/         → suppression
    
    FILTRAGE & RECHERCHE:
    ──────────────────
    - ?search=Alice              → cherche dans 'name' et 'student_id'
    - ?ordering=name             → tri par nom (A→Z)
    - ?ordering=-date_created    → tri par date récente (Z→A)
    
    EXEMPLE DE REQUÊTE (Frontend):
    ──────────────────────────
    fetch('/api/data/students/?search=Alice&ordering=name', {
      method: 'GET',
      credentials: 'include'  // important pour envoyer les cookies
    })
    .then(r => r.json())
    .then(data => {
      console.log(data.results);  // array of students
      console.log(data.count);    // total count
    });
    
    CRÉATION D'UN DOSSIER:
    ──────────────────
    POST /api/data/students/
    {
      "name": "Alice Dupont",
      "student_id": "STU001",
      "date_of_birth": "2005-01-15",
      "contact_number": "+33612345678",
      "email": "alice@example.com",
      "address": "123 Rue de la Paix, 75000 Paris",
      "blood_type": "O+",
      "allergies": "Pénicilline"
    }
    
    RÉPONSE (201 Created):
    ──────────────────
    {
      "id": 1,
      "name": "Alice Dupont",
      ...
      "vital_signs": [],
      "medical_histories": [],
      "consultations": []
    }
    
    OPTIMISATION:
    ──────────
    - Relations pré-chargées: vital_signs, medical_histories, consultations
    - Consultations incluent staff et prescriptions (évite N+1)
    """
    consultations_prefetch = Prefetch(
        'consultations',
        queryset=Consultation.objects.select_related('user').prefetch_related('prescriptions')
    )

    queryset = StudentRecord.objects.all().prefetch_related('vital_signs', 'medical_histories', consultations_prefetch)
    serializer_class = StudentRecordSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'id']
    ordering_fields = ['name', 'id', 'registered_at']

class ConsultationViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour les consultations médicales (CRUD + recherche).
    
    ENDPOINTS:
    ──────────
    GET    /api/data/consultations/         → liste paginée
    POST   /api/data/consultations/         → enregistrer une consultation
    GET    /api/data/consultations/{id}/    → détails
    PUT    /api/data/consultations/{id}/    → mise à jour
    DELETE /api/data/consultations/{id}/    → suppression
    
    RECHERCHE & TRI:
    ────────────
    - ?search=Alice        → cherche dans student name, staff name, notes
    - ?ordering=date       → tri par date croissante
    - ?ordering=-date      → tri par date décroissante
    
    EXEMPLE: CRÉER UNE CONSULTATION
    ──────────────────────────
    POST /api/data/consultations/
    {
      "student": 1,           // ID du dossier étudiant
      // l'utilisateur connecté sera utilisé automatiquement, pas besoin de
      // fournir de champ `user`
      "date": "2026-01-28T10:30:00Z",
      "reason": "Toux persistante",
      "diagnosis": "Grippe",
      "notes": "Repos recommandé",
      "status": "completed",  // ou "pending"
      "prescriptions": [...]  // sera géré via /api/data/prescriptions/
    }
    
    RÉPONSE (201 Created):
    ──────────────────
    {
      "id": 1,
      "student": {
        "id": 1,
        "name": "Alice Dupont",
        ...
      },
      "staff": {
        "id": 2,
        "name": "Dr. Martin",
        ...
      },
      "date": "2026-01-28T10:30:00Z",
      "reason": "Toux persistante",
      "diagnosis": "Grippe",
      "notes": "Repos recommandé",
      "status": "completed",
      "prescriptions": [...]
    }
    
    OPTIMISATION:
    ──────────
    - `student` et `staff` sont select_related (une seule requête)
    - `prescriptions` sont pré-chargées
    """
    queryset = Consultation.objects.select_related('student', 'user').prefetch_related('prescriptions').all()
    serializer_class = ConsultationSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['student__name', 'user__first_name', 'user__last_name', 'reason_for_consultation', 'diagnosis']
    ordering_fields = ['date_recorded', 'student__name', 'user__first_name', 'user__last_name']
    
    def perform_create(self, serializer):
        """Remplit automatiquement le champ `user` avec l'utilisateur courant."""
        if not serializer.validated_data.get('user'):
            serializer.save(user=self.request.user)
        else:
            serializer.save()

class VitalSignViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour les signes vitaux (constantes médicales).
    
    ENDPOINTS:
    ──────────
    GET    /api/data/vital-signs/           → liste complète
    POST   /api/data/vital-signs/           → enregistrer des signes vitaux
    GET    /api/data/vital-signs/{id}/      → détails
    PUT    /api/data/vital-signs/{id}/      → mise à jour
    DELETE /api/data/vital-signs/{id}/      → suppression
    
    EXEMPLE: ENREGISTRER LES SIGNES VITAUX
    ─────────────────────────────────
    POST /api/data/vital-signs/
    {
      "student": 1,                // ID du dossier
      "temperature": 37.2,         // en Celsius
      "heart_rate": 72,            // bpm (battements/min)
      "blood_pressure": "120/80",  // format systolique/diastolique
      "respiratory_rate": 16,      // respirations/min
      "oxygen_saturation": 98.0,   // % (SpO2)
      "timestamp": "2026-01-28T10:30:00Z"
    }
    
    RÉPONSE (201 Created):
    ──────────────────
    {
      "id": 1,
      "student": {
        "id": 1,
        "name": "Alice Dupont"
      },
      "temperature": 37.2,
      "heart_rate": 72,
      "blood_pressure": "120/80",
      "respiratory_rate": 16,
      "oxygen_saturation": 98.0,
      "timestamp": "2026-01-28T10:30:00Z"
    }
    
    NOTE: Les constantes sont enregistrées avec timestamp automatique.
    """
    # select_related student to avoid fetching student per-vitalsign in lists
    queryset = VitalSign.objects.select_related('student').all()
    serializer_class = VitalSignSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['student__name', 'temperature', 'heart_rate']
    ordering_fields = ['id','student__name', 'temperature', 'heart_rate', 'date_recorded']
     
class MedicalHistoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour les antécédents médicaux (maladies, traitements passés).
    
    ENDPOINTS:
    ──────────
    GET    /api/data/medical-histories/     → liste paginée
    POST   /api/data/medical-histories/     → enregistrer un antécédent
    GET    /api/data/medical-histories/{id}/→ détails
    PUT    /api/data/medical-histories/{id}/→ mise à jour
    DELETE /api/data/medical-histories/{id}/→ suppression
    
    RECHERCHE & TRI:
    ────────────
    - ?search=diabète        → cherche dans condition, notes, student name
    - ?ordering=date_diagnosed
    
    EXEMPLE: AJOUTER UN ANTÉCÉDENT
    ──────────────────────────
    POST /api/data/medical-histories/
    {
      "student": 1,
      "condition": "Diabète type 2",
      "date_diagnosed": "2023-06-15",
      "notes": "Traité par métformine 500mg 2x/jour"
    }
    
    RÉPONSE (201 Created):
    ──────────────────
    {
      "id": 1,
      "student": {
        "id": 1,
        "name": "Alice Dupont"
      },
      "condition": "Diabète type 2",
      "date_diagnosed": "2023-06-15",
      "notes": "Traité par métformine 500mg 2x/jour"
    }
    """
    queryset = MedicalHistory.objects.select_related('student').all()
    serializer_class = MedicalHistorySerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['id', 'student__name', 'chronic_diseases', 'allergies']
    ordering_fields = ['id', 'student__name', 'date_recorded']

class TransferedStudentViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour les transferts d'étudiants (changement d'établissement, etc.).
    
    ENDPOINTS:
    ──────────
    GET    /api/data/transfered-students/   → liste
    POST   /api/data/transfered-students/   → enregistrer un transfert
    GET    /api/data/transfered-students/{id}/→ détails
    PUT    /api/data/transfered-students/{id}/→ mise à jour
    DELETE /api/data/transfered-students/{id}/→ suppression
    
    EXEMPLE: ENREGISTRER UN TRANSFERT
    ──────────────────────────
    POST /api/data/transfered-students/
    {
      "student": 1,
      "destination": "Université Paris Sorbonne",
      "transfer_date": "2026-02-01",
      "reason": "Changement de formation",
      "notes": "Dossier médical à transférer"
    }
    """
    queryset = TransferedStudent.objects.select_related('student').all()
    serializer_class = TransferedStudentSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['id', 'student__name', 'reason', 'receiving_institution']
    ordering_fields = ['id', 'student__name', 'receiving_institution']
    
class PrescriptionViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour les prescriptions médicales.
    
    ENDPOINTS:
    ──────────
    GET    /api/data/prescriptions/         → liste paginée
    POST   /api/data/prescriptions/         → créer une prescription
    GET    /api/data/prescriptions/{id}/    → détails
    PUT    /api/data/prescriptions/{id}/    → mise à jour
    DELETE /api/data/prescriptions/{id}/    → suppression
    
    RECHERCHE & TRI:
    ────────────
    - ?search=paracétamol   → cherche dans medication_name, student name
    - ?ordering=-date_prescribed
    
    EXEMPLE: PRESCRIRE UN MÉDICAMENT
    ────────────────────────────
    POST /api/data/prescriptions/
    {
      "consultation": 1,                  // ID de la consultation
      "medication_name": "Paracétamol",
      "dosage": "500mg",
      "frequency": "3 fois par jour",
      "duration_days": 5,
      "date_prescribed": "2026-01-28T10:30:00Z",
      "instructions": "À prendre avec de la nourriture"
    }
    
    RÉPONSE (201 Created):
    ──────────────────
    {
      "id": 1,
      "consultation": {
        "id": 1,
        "student": {
          "id": 1,
          "name": "Alice Dupont"
        },
        "staff": {...},
        "date": "2026-01-28T10:30:00Z"
      },
      "medication_name": "Paracétamol",
      "dosage": "500mg",
      "frequency": "3 fois par jour",
      "duration_days": 5,
      "date_prescribed": "2026-01-28T10:30:00Z",
      "instructions": "À prendre avec de la nourriture"
    }
    
    OPTIMISATION:
    ──────────
    - consultation et son student sont select_related (une seule requête)
    """
    # Précharger consultation et son étudiant pour éviter accès répétitif
    queryset = Prescription.objects.select_related('consultation', 'consultation__student').all()
    serializer_class = PrescriptionSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['medication_name', 'consultation__student__name']
    ordering_fields = ['date_recorded', 'medication_name']