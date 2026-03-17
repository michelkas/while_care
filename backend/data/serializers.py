from rest_framework import serializers
from .models import StudentRecord, VitalSign, TransferedStudent, MedicalHistory, Consultation, Prescription


class VitalSignSerializer(serializers.ModelSerializer):
    """Serializer front-friendly pour VitalSign.

    - `student` est read-only (présenté par StudentRecord pour GET)
    - `student_id` est write-only pour créer/mettre à jour via le endpoint `vital-signs`
    """
    student = serializers.PrimaryKeyRelatedField(read_only=True)
    student_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = VitalSign
        fields = ['id', 'student', 'student_id', 'temperature', 'heart_rate', 'oxygen_saturation', 'blood_pressure', 'pulse', 'respiration_rate', 'date_recorded']

    def create(self, validated_data):
        student_id = validated_data.pop('student_id', None)
        if student_id:
            validated_data['student_id'] = student_id
        return super().create(validated_data)


class TransferedStudentSerializer(serializers.ModelSerializer):
    student = serializers.PrimaryKeyRelatedField(read_only=True)
    student_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = TransferedStudent
        fields = ['id', 'student', 'student_id', 'transfer_date', 'reason', 'receiving_institution']

    def create(self, validated_data):
        student_id = validated_data.pop('student_id', None)
        if student_id:
            validated_data['student_id'] = student_id
        return super().create(validated_data)


class MedicalHistorySerializer(serializers.ModelSerializer):
    student = serializers.PrimaryKeyRelatedField(read_only=True)
    student_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = MedicalHistory
        fields = ['id', 'student', 'student_id', 'chronic_diseases', 'allergies', 'long_term_treatments', 'lifestyle_habits', 'date_recorded']

    def create(self, validated_data):
        student_id = validated_data.pop('student_id', None)
        if student_id:
            validated_data['student_id'] = student_id
        return super().create(validated_data)


class PrescriptionSerializer(serializers.ModelSerializer):
    consultation = serializers.PrimaryKeyRelatedField(read_only=True)
    consultation_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = Prescription
        fields = ['id', 'consultation', 'consultation_id', 'medication_name', 'dosage', 'frequency', 'duration', 'date_recorded']

    def create(self, validated_data):
        consultation_id = validated_data.pop('consultation_id', None)
        if consultation_id:
            validated_data['consultation_id'] = consultation_id
        return super().create(validated_data)


class ConsultationSerializer(serializers.ModelSerializer):
    # relations explicites pour le frontend: read-only pour GET, write-only *_id pour POST/PUT
    student = serializers.PrimaryKeyRelatedField(read_only=True)
    student_id = serializers.IntegerField(write_only=True, required=False)
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    user_id = serializers.IntegerField(write_only=True, required=False)
    # prescriptions fournis en lecture seule; création via endpoint `prescriptions`
    prescriptions = PrescriptionSerializer(many=True, read_only=True)

    class Meta:
        model = Consultation
        fields = ['id', 'student', 'student_id', 'user', 'user_id', 'reason_for_consultation', 'diagnosis', 'date_recorded', 'prescriptions']


class StudentRecordSerializer(serializers.ModelSerializer):
    """Serializer principal pour StudentRecord.

    - Les champs liés sont renvoyés en lecture (nested) pour afficher facilement les données côté frontend.
    - Pour créer/mettre à jour des éléments liés, le frontend doit appeler les endpoints dédiés (ex: `vital-signs`, `medical-histories`).
    Cela évite la complexité des nested writes côté API et rend l'usage plus simple pour le frontend.
    """
    vital_signs = VitalSignSerializer(many=True, read_only=True)
    transfer_info = TransferedStudentSerializer(read_only=True)
    medical_histories = MedicalHistorySerializer(many=True, read_only=True)
    consultations = ConsultationSerializer(many=True, read_only=True)

    class Meta:
        model = StudentRecord
        fields = ['id', 'name', 'first_name', 'last_name', 'matricule', 'contact', 'adress', 'tutor', 'tutor_contact', 'tutor_adress', 'transfered', 'registered_at', 'vital_signs', 'transfer_info', 'medical_histories', 'consultations']