from rest_framework import serializers
from django.contrib.auth.models import User
from core.models import Organization, Facility, IngestionJob, EmissionsRecord, AuditLog

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']

class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ['id', 'name', 'created_at']

class FacilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Facility
        fields = ['id', 'organization', 'code', 'name', 'region', 'facility_type']

class IngestionJobSerializer(serializers.ModelSerializer):
    created_by_detail = UserSerializer(source='created_by', read_only=True)
    
    class Meta:
        model = IngestionJob
        fields = ['id', 'organization', 'source_type', 'filename', 'status', 'error_log', 'records_count', 'created_by', 'created_by_detail', 'created_at']

class EmissionsRecordSerializer(serializers.ModelSerializer):
    facility_detail = FacilitySerializer(source='facility', read_only=True)
    ingestion_job_detail = IngestionJobSerializer(source='ingestion_job', read_only=True)
    
    class Meta:
        model = EmissionsRecord
        fields = [
            'id', 'organization', 'facility', 'facility_detail', 'ingestion_job', 'ingestion_job_detail',
            'source_type', 'scope', 'category', 'activity_date', 'start_date', 'end_date',
            'raw_quantity', 'raw_unit', 'normalized_quantity', 'normalized_unit',
            'emissions_factor', 'emissions_factor_source', 'co2e_kg',
            'status', 'flagged_suspicious', 'suspicious_reason', 'raw_data',
            'created_at', 'updated_at'
        ]

class AuditLogSerializer(serializers.ModelSerializer):
    user_detail = UserSerializer(source='user', read_only=True)
    record_detail = EmissionsRecordSerializer(source='record', read_only=True)

    class Meta:
        model = AuditLog
        fields = ['id', 'organization', 'record', 'record_detail', 'user', 'user_detail', 'action', 'changes', 'timestamp']
