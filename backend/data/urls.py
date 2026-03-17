from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (StudentRecordViewSet, 
                    ConsultationViewSet, 
                    VitalSignViewSet,
                    MedicalHistoryViewSet, 
                    TransferedStudentViewSet,
                    PrescriptionViewSet, 
                    IndexViewset)

router = DefaultRouter()
router.register(r"student-records", StudentRecordViewSet, basename="studentrecord")
router.register(r"consultations", ConsultationViewSet, basename="consultation")
router.register(r"vital-signs", VitalSignViewSet, basename="vitalsign")
router.register(r"medical-histories", MedicalHistoryViewSet, basename="medicalhistory")
router.register(r"transfered-students", TransferedStudentViewSet, basename="transferedstudent")
router.register(r"prescriptions", PrescriptionViewSet, basename="prescription")
router.register(r"index",IndexViewset, basename="index" )

urlpatterns = [
    path("", include(router.urls)),
    ]