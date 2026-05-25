import csv
import io
import json
from decimal import Decimal
from datetime import datetime
from django.db import transaction
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated

from core.models import Organization, Facility, IngestionJob, EmissionsRecord, AuditLog
from core.serializers import FacilitySerializer, IngestionJobSerializer, EmissionsRecordSerializer, AuditLogSerializer
from core.calculators import (
    calculate_sap_emissions, 
    calculate_utility_proration, 
    calculate_flight_emissions, 
    calculate_hotel_emissions, 
    calculate_ground_emissions
)
from core.anomalies import check_sap_anomaly, check_utility_anomaly, check_travel_anomaly

# Helper to format changes for Audit Log
def diff_dicts(old_val, new_val):
    changes = {}
    for k in new_val.keys():
        if k in ['updated_at', 'created_at', 'raw_data']:
            continue
        old_item = old_val.get(k)
        new_item = new_val.get(k)
        if isinstance(old_item, Decimal):
            old_item = float(old_item)
        if isinstance(new_item, Decimal):
            new_item = float(new_item)
        if old_item != new_item:
            changes[k] = {'old': old_item, 'new': new_item}
    return changes

class AuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        action = request.data.get('action')
        if action == 'login':
            username = request.data.get('username')
            password = request.data.get('password')
            user = authenticate(username=username, password=password)
            if user:
                login(request, user)
                # Find or create a default organization for the user
                org, _ = Organization.objects.get_or_create(name="Breathe ESG Enterprise")
                return Response({
                    'status': 'success', 
                    'username': user.username,
                    'organization_id': org.id,
                    'organization_name': org.name
                })
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)
        
        elif action == 'logout':
            logout(request)
            return Response({'status': 'logged_out'})
            
        elif action == 'register':
            username = request.data.get('username')
            password = request.data.get('password')
            email = request.data.get('email', '')
            if User.objects.filter(username=username).exists():
                return Response({'error': 'Username already exists'}, status=status.HTTP_400_BAD_REQUEST)
            user = User.objects.create_user(username=username, password=password, email=email)
            org, _ = Organization.objects.get_or_create(name="Breathe ESG Enterprise")
            login(request, user)
            return Response({
                'status': 'success', 
                'username': user.username,
                'organization_id': org.id,
                'organization_name': org.name
            })
            
        return Response({'error': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)

class DashboardStatsView(APIView):
    permission_classes = [AllowAny] # Simple for prototype access

    def get(self, request):
        # Default to first organization for ease of use in prototype
        org = Organization.objects.first()
        if not org:
            org = Organization.objects.create(name="Breathe ESG Enterprise")
            
        records = EmissionsRecord.objects.filter(organization=org)
        
        # Calculate summary statistics
        total_co2 = 0
        scope1_co2 = 0
        scope2_co2 = 0
        scope3_co2 = 0
        
        pending_count = 0
        approved_count = 0
        suspicious_count = 0
        
        category_breakdown = {}
        monthly_trend = {}
        facility_breakdown = {}

        for rec in records:
            # Stats filters
            if rec.status == 'PENDING':
                pending_count += 1
            elif rec.status == 'APPROVED':
                approved_count += 1
                
            if rec.flagged_suspicious:
                suspicious_count += 1
                
            co2 = float(rec.co2e_kg)
            total_co2 += co2
            
            # Scope breakdown
            if rec.scope == 1:
                scope1_co2 += co2
            elif rec.scope == 2:
                scope2_co2 += co2
            elif rec.scope == 3:
                scope3_co2 += co2
                
            # Category breakdown
            category_breakdown[rec.category] = category_breakdown.get(rec.category, 0) + co2
            
            # Monthly trend
            month_str = rec.activity_date.strftime("%Y-%m")
            monthly_trend[month_str] = monthly_trend.get(month_str, 0) + co2
            
            # Facility breakdown
            fac_name = rec.facility.name if rec.facility else "Unmapped/Global"
            facility_breakdown[fac_name] = facility_breakdown.get(fac_name, 0) + co2

        # Sort monthly trend
        sorted_trend = [{"month": k, "co2e": round(v, 2)} for k, v in sorted(monthly_trend.items())]
        
        # Format breakdowns for Recharts
        formatted_categories = [{"category": k, "co2e": round(v, 2)} for k, v in category_breakdown.items()]
        formatted_facilities = [{"facility": k, "co2e": round(v, 2)} for k, v in facility_breakdown.items()]

        return Response({
            'organization': org.name,
            'total_co2e_kg': round(total_co2, 2),
            'scope_breakdown': {
                'scope1': round(scope1_co2, 2),
                'scope2': round(scope2_co2, 2),
                'scope3': round(scope3_co2, 2)
            },
            'status_breakdown': {
                'pending': pending_count,
                'approved': approved_count,
                'suspicious': suspicious_count,
                'total': records.count()
            },
            'categories': formatted_categories,
            'facilities': formatted_facilities,
            'monthly_trend': sorted_trend
        })

class DataIngestionView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        org = Organization.objects.first()
        if not org:
            org = Organization.objects.create(name="Breathe ESG Enterprise")
            
        source_type = request.data.get('source_type')
        if not source_type:
            return Response({'error': 'source_type is required'}, status=status.HTTP_400_BAD_REQUEST)
            
        # Create an ingestion job record
        job = IngestionJob.objects.create(
            organization=org,
            source_type=source_type,
            filename=request.FILES.get('file').name if 'file' in request.FILES else 'API Sync',
            status='SUCCESS',
            records_count=0
        )
        
        try:
            if source_type == 'SAP':
                file_obj = request.FILES.get('file')
                if not file_obj:
                    raise ValueError("No file uploaded for SAP ingestion")
                
                # Parse SAP CSV
                decoded_file = file_obj.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                
                count = 0
                warnings_found = False
                
                for row in reader:
                    # Required SAP columns: WERKS (plant), MATNR (material), MENGE (quantity), MEINS (unit), WRBTR (cost), BUDAT (posting date)
                    werks = row.get('WERKS')
                    matnr = row.get('MATNR')
                    menge = float(row.get('MENGE', 0))
                    meins = row.get('MEINS')
                    wrbtr = float(row.get('WRBTR', 0))
                    budat_str = row.get('BUDAT')
                    
                    if not all([werks, matnr, menge, meins, wrbtr, budat_str]):
                        continue # Skip corrupted/empty SAP rows
                        
                    # Parse date (handles DD.MM.YYYY and YYYY-MM-DD)
                    try:
                        if '.' in budat_str:
                            activity_date = datetime.strptime(budat_str, "%d.%m.%Y").date()
                        else:
                            activity_date = datetime.strptime(budat_str, "%Y-%m-%d").date()
                    except ValueError:
                        activity_date = datetime.now().date()
                        
                    # Find or create Facility from SAP plant code (e.g. WERKS 1000)
                    facility, _ = Facility.objects.get_or_create(
                        organization=org,
                        code=werks,
                        defaults={'name': f"SAP Plant {werks}", 'region': 'US-EAST', 'facility_type': 'PLANT'}
                    )
                    
                    # Calculate carbon
                    calc = calculate_sap_emissions(matnr, menge, meins)
                    
                    # Check anomalies
                    is_suspicious, reason = check_sap_anomaly(row)
                    if is_suspicious:
                        warnings_found = True
                        
                    # Create Emissions Record
                    rec = EmissionsRecord.objects.create(
                        organization=org,
                        facility=facility,
                        ingestion_job=job,
                        source_type='SAP',
                        scope=calc['scope'],
                        category=calc['category'],
                        activity_date=activity_date,
                        raw_quantity=Decimal(str(menge)),
                        raw_unit=meins,
                        normalized_quantity=calc['normalized_quantity'],
                        normalized_unit=calc['normalized_unit'],
                        emissions_factor=calc['emissions_factor'],
                        emissions_factor_source=calc['emissions_factor_source'],
                        co2e_kg=calc['co2e_kg'],
                        status='PENDING',
                        flagged_suspicious=is_suspicious,
                        suspicious_reason=reason,
                        raw_data=row
                    )
                    
                    # Write Audit Log
                    AuditLog.objects.create(
                        organization=org,
                        record=rec,
                        action='CREATE',
                        changes={'ingested': True}
                    )
                    count += 1
                
                job.records_count = count
                if warnings_found:
                    job.status = 'WARNING'
                job.save()
                
                return Response(IngestionJobSerializer(job).data)
                
            elif source_type == 'UTILITY':
                file_obj = request.FILES.get('file')
                if not file_obj:
                    raise ValueError("No file uploaded for Utility ingestion")
                
                decoded_file = file_obj.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                
                count = 0
                warnings_found = False
                
                for row in reader:
                    # Utility Portal headers: METER_ID, START_DATE, END_DATE, USAGE_KWH, AMOUNT
                    meter_id = row.get('METER_ID')
                    start_str = row.get('START_DATE')
                    end_str = row.get('END_DATE')
                    usage = float(row.get('USAGE_KWH', 0))
                    amount = float(row.get('AMOUNT', 0))
                    
                    if not all([meter_id, start_str, end_str, usage, amount]):
                        continue
                        
                    # Get Facility by Meter ID
                    facility, _ = Facility.objects.get_or_create(
                        organization=org,
                        code=meter_id,
                        defaults={'name': f"Utility Meter {meter_id}", 'region': 'US-EAST', 'facility_type': 'PLANT'}
                    )
                    
                    # Prorate and calculate carbon
                    splits = calculate_utility_proration(start_str, end_str, usage, amount, facility.region)
                    
                    # Check anomalies on original bill row
                    is_suspicious, reason = check_utility_anomaly(row)
                    if is_suspicious:
                        warnings_found = True
                        
                    # Create records for splits
                    for split in splits:
                        rec = EmissionsRecord.objects.create(
                            organization=org,
                            facility=facility,
                            ingestion_job=job,
                            source_type='UTILITY',
                            scope=2,
                            category='Purchased Electricity',
                            activity_date=split['activity_date'],
                            start_date=split['start_date'],
                            end_date=split['end_date'],
                            raw_quantity=split['kwh'],
                            raw_unit='kWh',
                            normalized_quantity=split['kwh'],
                            normalized_unit='kWh',
                            emissions_factor=split['emissions_factor'],
                            emissions_factor_source=split['emissions_factor_source'],
                            co2e_kg=split['co2e_kg'],
                            status='PENDING',
                            flagged_suspicious=is_suspicious,
                            suspicious_reason=reason if is_suspicious else "",
                            raw_data=row
                        )
                        
                        AuditLog.objects.create(
                            organization=org,
                            record=rec,
                            action='CREATE',
                            changes={'prorated_split': True}
                        )
                        count += 1
                
                job.records_count = count
                if warnings_found:
                    job.status = 'WARNING'
                job.save()
                
                return Response(IngestionJobSerializer(job).data)
                
            elif source_type == 'TRAVEL':
                # Simulated API Pull from TMS payload
                tms_payload = request.data.get('payload', [])
                if not tms_payload:
                    raise ValueError("Empty payload provided for Travel API Ingestion")
                    
                count = 0
                warnings_found = False
                
                for item in tms_payload:
                    service_type = item.get('service_type', '').upper()
                    date_str = item.get('booking_date', datetime.now().strftime("%Y-%m-%d"))
                    activity_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                    
                    # Perform custom calculations depending on the travel service type
                    if service_type == 'FLIGHT':
                        origin = item.get('origin', '')
                        dest = item.get('destination', '')
                        cabin = item.get('cabin_class', 'ECONOMY')
                        
                        calc = calculate_flight_emissions(origin, dest, cabin)
                        
                        raw_qty = calc['distance_km']
                        raw_unit = 'KM'
                        norm_qty = calc['distance_km']
                        norm_unit = 'KM'
                        factor = calc['emissions_factor']
                        factor_src = calc['emissions_factor_source']
                        co2e = calc['co2e_kg']
                        cat_label = f"Flights ({origin}->{dest})"
                        
                    elif service_type == 'HOTEL':
                        nights = int(item.get('nights', 1))
                        city = item.get('city', '')
                        country = item.get('country', 'US')
                        
                        calc = calculate_hotel_emissions(nights, country)
                        
                        raw_qty = Decimal(nights)
                        raw_unit = 'Room-Nights'
                        norm_qty = Decimal(nights)
                        norm_unit = 'Room-Nights'
                        factor = calc['emissions_factor']
                        factor_src = calc['emissions_factor_source']
                        co2e = calc['co2e_kg']
                        cat_label = f"Hotels ({city})"
                        
                    elif service_type == 'GROUND':
                        dist = float(item.get('distance', 0))
                        unit = item.get('unit', 'KM')
                        vehicle = item.get('vehicle_type', 'ICE_CAR')
                        
                        calc = calculate_ground_emissions(dist, unit, vehicle)
                        
                        raw_qty = Decimal(str(dist))
                        raw_unit = unit
                        norm_qty = calc['normalized_distance_km']
                        norm_unit = 'KM'
                        factor = calc['emissions_factor']
                        factor_src = calc['emissions_factor_source']
                        co2e = calc['co2e_kg']
                        cat_label = f"Ground Transport ({vehicle})"
                        
                    else:
                        continue
                        
                    # Check anomaly
                    is_suspicious, reason = check_travel_anomaly(item)
                    if is_suspicious:
                        warnings_found = True
                        
                    rec = EmissionsRecord.objects.create(
                        organization=org,
                        facility=None, # Business travel is organization-wide, not plant-specific
                        ingestion_job=job,
                        source_type='TRAVEL',
                        scope=3,
                        category=cat_label,
                        activity_date=activity_date,
                        raw_quantity=raw_qty,
                        raw_unit=raw_unit,
                        normalized_quantity=norm_qty,
                        normalized_unit=norm_unit,
                        emissions_factor=factor,
                        emissions_factor_source=factor_src,
                        co2e_kg=co2e,
                        status='PENDING',
                        flagged_suspicious=is_suspicious,
                        suspicious_reason=reason,
                        raw_data=item
                    )
                    
                    AuditLog.objects.create(
                        organization=org,
                        record=rec,
                        action='CREATE',
                        changes={'ingested': True}
                    )
                    count += 1
                    
                job.records_count = count
                if warnings_found:
                    job.status = 'WARNING'
                job.save()
                
                return Response(IngestionJobSerializer(job).data)
                
            else:
                return Response({'error': f'Unsupported source type: {source_type}'}, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            job.status = 'FAILED'
            job.error_log = str(e)
            job.save()
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class EmissionsRecordViewSet(viewsets.ModelViewSet):
    serializer_class = EmissionsRecordSerializer
    queryset = EmissionsRecord.objects.all().order_by('-created_at')
    permission_classes = [AllowAny]

    def get_queryset(self):
        org = Organization.objects.first()
        if not org:
            org = Organization.objects.create(name="Breathe ESG Enterprise")
        qs = EmissionsRecord.objects.filter(organization=org)
        
        # Filtering
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
            
        scope_filter = self.request.query_params.get('scope')
        if scope_filter:
            qs = qs.filter(scope=scope_filter)
            
        source_filter = self.request.query_params.get('source_type')
        if source_filter:
            qs = qs.filter(source_type=source_filter)
            
        suspicious_filter = self.request.query_params.get('suspicious')
        if suspicious_filter == 'true':
            qs = qs.filter(flagged_suspicious=True)
            
        return qs.order_by('-created_at')

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        """
        Custom update to log diffs, recalculate values, and track in Audit Log.
        """
        instance = self.get_object()
        old_data = EmissionsRecordSerializer(instance).data
        
        # Retrieve incoming values
        raw_quantity = request.data.get('raw_quantity', instance.raw_quantity)
        raw_unit = request.data.get('raw_unit', instance.raw_unit)
        emissions_factor = request.data.get('emissions_factor', instance.emissions_factor)
        status_val = request.data.get('status', instance.status)
        
        # Compute normalized quantities & emissions
        # Convert values to Decimals for precision
        raw_qty_dec = Decimal(str(raw_quantity))
        ef_dec = Decimal(str(emissions_factor))
        
        # Let's perform simple normalization (since it was already normalized,
        # we adjust proportional to new raw quantity vs old raw quantity if unit didn't change)
        if raw_unit == instance.raw_unit and instance.raw_quantity > 0:
            ratio = raw_qty_dec / instance.raw_quantity
            normalized_quantity = instance.normalized_quantity * ratio
        else:
            normalized_quantity = raw_qty_dec # Fallback
            
        co2e_kg = normalized_quantity * ef_dec
        
        # Apply changes to instance
        instance.raw_quantity = raw_qty_dec
        instance.raw_unit = raw_unit
        instance.normalized_quantity = normalized_quantity
        instance.emissions_factor = ef_dec
        instance.co2e_kg = co2e_kg
        instance.status = status_val
        
        # If analyst manually approved, unflag suspicious
        if status_val == 'APPROVED':
            instance.flagged_suspicious = False
            
        instance.save()
        
        # Compute difference
        new_data = EmissionsRecordSerializer(instance).data
        changes = diff_dicts(old_data, new_data)
        
        # Log to Audit Trail
        if changes:
            AuditLog.objects.create(
                organization=instance.organization,
                record=instance,
                action='UPDATE',
                changes=changes
            )
            
        return Response(new_data)

    @action(detail=False, methods=['post'])
    @transaction.atomic
    def bulk_approve(self, request):
        ids = request.data.get('ids', [])
        records = EmissionsRecord.objects.filter(id__in=ids)
        count = 0
        for rec in records:
            if rec.status != 'APPROVED':
                old_status = rec.status
                rec.status = 'APPROVED'
                rec.flagged_suspicious = False
                rec.save()
                
                AuditLog.objects.create(
                    organization=rec.organization,
                    record=rec,
                    action='APPROVE',
                    changes={'status': {'old': old_status, 'new': 'APPROVED'}}
                )
                count += 1
        return Response({'message': f'Successfully approved {count} records.'})

    @action(detail=False, methods=['post'])
    @transaction.atomic
    def bulk_reject(self, request):
        ids = request.data.get('ids', [])
        records = EmissionsRecord.objects.filter(id__in=ids)
        count = 0
        for rec in records:
            if rec.status != 'REJECTED':
                old_status = rec.status
                rec.status = 'REJECTED'
                rec.save()
                
                AuditLog.objects.create(
                    organization=rec.organization,
                    record=rec,
                    action='REJECT',
                    changes={'status': {'old': old_status, 'new': 'REJECTED'}}
                )
                count += 1
        return Response({'message': f'Successfully rejected {count} records.'})

class AuditLogListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        org = Organization.objects.first()
        if not org:
            org = Organization.objects.create(name="Breathe ESG Enterprise")
        logs = AuditLog.objects.filter(organization=org).order_by('-timestamp')
        return Response(AuditLogSerializer(logs, many=True).data)

class IngestionJobViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = IngestionJobSerializer
    
    def get_queryset(self):
        org = Organization.objects.first()
        if not org:
            org = Organization.objects.create(name="Breathe ESG Enterprise")
        return IngestionJob.objects.filter(organization=org).order_by('-created_at')

