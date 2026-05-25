from django.db import models
from django.contrib.auth.models import User

class Organization(models.Model):
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Facility(models.Model):
    FACILITY_TYPES = [
        ('PLANT', 'Manufacturing Plant'),
        ('OFFICE', 'Corporate Office'),
        ('RETAIL', 'Retail Store'),
        ('WAREHOUSE', 'Warehouse/Distribution Center'),
    ]
    
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='facilities')
    code = models.CharField(max_length=100, help_text="ERP code or meter ID (e.g. WERKS code 1000 or Meter ID)")
    name = models.CharField(max_length=255)
    region = models.CharField(max_length=100, help_text="Region for grid factors (e.g. US-EAST, DE, IN)")
    facility_type = models.CharField(max_length=50, choices=FACILITY_TYPES, default='PLANT')

    class Meta:
        unique_together = ('organization', 'code')

    def __str__(self):
        return f"{self.name} ({self.code})"

class IngestionJob(models.Model):
    SOURCE_TYPES = [
        ('SAP', 'SAP Fuel & Procurement'),
        ('UTILITY', 'Utility Electricity Portal'),
        ('TRAVEL', 'Corporate Travel Platform'),
    ]
    
    STATUS_CHOICES = [
        ('SUCCESS', 'Success'),
        ('WARNING', 'Warning (Anomalies Found)'),
        ('FAILED', 'Failed'),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='ingestion_jobs')
    source_type = models.CharField(max_length=50, choices=SOURCE_TYPES)
    filename = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SUCCESS')
    error_log = models.TextField(blank=True, null=True)
    records_count = models.IntegerField(default=0)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.source_type} Job {self.id} ({self.status})"

class EmissionsRecord(models.Model):
    SCOPE_CHOICES = [
        (1, 'Scope 1 - Direct Emissions'),
        (2, 'Scope 2 - Indirect Emissions (Purchased Electricity)'),
        (3, 'Scope 3 - Other Indirect Emissions (Travel, etc.)'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved & Locked'),
        ('REJECTED', 'Rejected'),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='emissions_records')
    facility = models.ForeignKey(Facility, on_delete=models.SET_NULL, null=True, blank=True, related_name='emissions_records')
    ingestion_job = models.ForeignKey(IngestionJob, on_delete=models.CASCADE, related_name='records')
    
    source_type = models.CharField(max_length=50, choices=IngestionJob.SOURCE_TYPES)
    scope = models.IntegerField(choices=SCOPE_CHOICES)
    category = models.CharField(max_length=100, help_text="e.g. Stationary Combustion, Flights, Hotels")
    
    # Dates
    activity_date = models.DateField(help_text="Primary reference date or proration midpoint")
    start_date = models.DateField(null=True, blank=True, help_text="Start of billing period (if applicable)")
    end_date = models.DateField(null=True, blank=True, help_text="End of billing period (if applicable)")
    
    # Quantities
    raw_quantity = models.DecimalField(max_digits=18, decimal_places=4)
    raw_unit = models.CharField(max_length=50)
    normalized_quantity = models.DecimalField(max_digits=18, decimal_places=4)
    normalized_unit = models.CharField(max_length=50)
    
    # Carbon Math
    emissions_factor = models.DecimalField(max_digits=12, decimal_places=6)
    emissions_factor_source = models.CharField(max_length=255)
    co2e_kg = models.DecimalField(max_digits=18, decimal_places=4)
    
    # Sign-off & Audit state
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    flagged_suspicious = models.BooleanField(default=False)
    suspicious_reason = models.TextField(blank=True, null=True)
    
    # Source of truth tracking
    raw_data = models.JSONField(help_text="Verbatim row data ingested from source")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.category} - {self.co2e_kg} kg CO2e ({self.status})"

class AuditLog(models.Model):
    ACTIONS = [
        ('CREATE', 'Record Ingested'),
        ('UPDATE', 'Record Edited'),
        ('APPROVE', 'Record Approved'),
        ('REJECT', 'Record Rejected'),
        ('DELETE', 'Record Deleted'),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='audit_logs')
    record = models.ForeignKey(EmissionsRecord, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTIONS)
    changes = models.JSONField(default=dict, help_text="Stores before/after details of edits")
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.action} on record {self.record_id} at {self.timestamp}"
