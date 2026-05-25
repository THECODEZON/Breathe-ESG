import random
from datetime import datetime, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import Organization, Facility, IngestionJob, EmissionsRecord, AuditLog
from core.calculators import (
    calculate_sap_emissions, 
    calculate_utility_proration, 
    calculate_flight_emissions, 
    calculate_hotel_emissions, 
    calculate_ground_emissions
)

class Command(BaseCommand):
    help = "Generates mock ESG data for development and demonstration"

    def handle(self, *args, **options):
        self.stdout.write("Generating mock Breathe ESG data...")

        # 1. Create Analyst User
        user, created = User.objects.get_or_create(username="analyst")
        if created:
            user.set_password("breatheesg")
            user.email = "analyst@company.com"
            user.save()
            self.stdout.write(self.style.SUCCESS("Created user 'analyst' with password 'breatheesg'"))
        else:
            self.stdout.write("User 'analyst' already exists.")

        # 2. Create Organization
        org, _ = Organization.objects.get_or_create(name="Breathe ESG Enterprise")

        # 3. Create Facilities
        facilities_data = [
            {'code': 'WERKS_1000', 'name': 'Houston Refinery', 'region': 'US-EAST', 'facility_type': 'PLANT'},
            {'code': 'WERKS_2000', 'name': 'Munich Engine Assembly', 'region': 'DE', 'facility_type': 'PLANT'},
            {'code': 'METER_99812', 'name': 'New York HQ Office', 'region': 'US-EAST', 'facility_type': 'OFFICE'},
            {'code': 'METER_12948', 'name': 'Berlin R&D Hub', 'region': 'DE', 'facility_type': 'OFFICE'},
            {'code': 'METER_88319', 'name': 'Chennai Components Plant', 'region': 'IN', 'facility_type': 'PLANT'},
        ]

        facilities = {}
        for fac_info in facilities_data:
            fac, _ = Facility.objects.update_or_create(
                organization=org,
                code=fac_info['code'],
                defaults={
                    'name': fac_info['name'],
                    'region': fac_info['region'],
                    'facility_type': fac_info['facility_type']
                }
            )
            facilities[fac_info['code']] = fac

        # Clear existing data to avoid cluttering runs
        EmissionsRecord.objects.all().delete()
        IngestionJob.objects.all().delete()
        AuditLog.objects.all().delete()

        # 4. Generate Historical APPROVED Data (Last 12 Months)
        # This gives a rich trend in the dashboard charts
        job_hist = IngestionJob.objects.create(
            organization=org,
            source_type='SAP',
            filename='historical_data_sync.csv',
            status='SUCCESS',
            records_count=0
        )

        today = datetime.now().date()
        record_count = 0

        # Generate month-by-month historical records
        for i in range(12, 0, -1):
            target_date = today - timedelta(days=i * 30)
            
            # Scope 1 - Fuels from SAP
            # Houston Plant - Diesel
            diesel_qty = random.randint(4000, 8000)
            calc_diesel = calculate_sap_emissions('DIESEL', diesel_qty, 'L')
            rec1 = EmissionsRecord.objects.create(
                organization=org,
                facility=facilities['WERKS_1000'],
                ingestion_job=job_hist,
                source_type='SAP',
                scope=1,
                category=calc_diesel['category'],
                activity_date=target_date,
                raw_quantity=Decimal(diesel_qty),
                raw_unit='L',
                normalized_quantity=calc_diesel['normalized_quantity'],
                normalized_unit=calc_diesel['normalized_unit'],
                emissions_factor=calc_diesel['emissions_factor'],
                emissions_factor_source=calc_diesel['emissions_factor_source'],
                co2e_kg=calc_diesel['co2e_kg'],
                status='APPROVED',
                raw_data={'WERKS': 'WERKS_1000', 'MATNR': 'DIESEL', 'MENGE': diesel_qty, 'MEINS': 'L', 'BUDAT': target_date.strftime("%Y-%m-%d")}
            )
            record_count += 1

            # Munich Plant - Natural Gas
            gas_qty = random.randint(3000, 6000)
            calc_gas = calculate_sap_emissions('NATURAL_GAS', gas_qty, 'M3')
            rec2 = EmissionsRecord.objects.create(
                organization=org,
                facility=facilities['WERKS_2000'],
                ingestion_job=job_hist,
                source_type='SAP',
                scope=1,
                category=calc_gas['category'],
                activity_date=target_date,
                raw_quantity=Decimal(gas_qty),
                raw_unit='M3',
                normalized_quantity=calc_gas['normalized_quantity'],
                normalized_unit=calc_gas['normalized_unit'],
                emissions_factor=calc_gas['emissions_factor'],
                emissions_factor_source=calc_gas['emissions_factor_source'],
                co2e_kg=calc_gas['co2e_kg'],
                status='APPROVED',
                raw_data={'WERKS': 'WERKS_2000', 'MATNR': 'NATURAL_GAS', 'MENGE': gas_qty, 'MEINS': 'M3', 'BUDAT': target_date.strftime("%Y-%m-%d")}
            )
            record_count += 1

            # Scope 2 - Electricity bills
            # NY Office
            ny_kwh = random.randint(15000, 25000)
            ny_cost = ny_kwh * 0.15
            splits = calculate_utility_proration(
                (target_date - timedelta(days=15)).strftime("%Y-%m-%d"),
                (target_date + timedelta(days=14)).strftime("%Y-%m-%d"),
                ny_kwh, ny_cost, 'US-EAST'
            )
            for split in splits:
                EmissionsRecord.objects.create(
                    organization=org,
                    facility=facilities['METER_99812'],
                    ingestion_job=job_hist,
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
                    status='APPROVED',
                    raw_data={'METER_ID': 'METER_99812', 'USAGE_KWH': ny_kwh, 'AMOUNT': ny_cost, 'START_DATE': (target_date - timedelta(days=15)).strftime("%Y-%m-%d")}
                )
                record_count += 1

            # Chennai Plant
            ch_kwh = random.randint(30000, 50000)
            ch_cost = ch_kwh * 0.08
            ch_splits = calculate_utility_proration(
                (target_date - timedelta(days=15)).strftime("%Y-%m-%d"),
                (target_date + timedelta(days=14)).strftime("%Y-%m-%d"),
                ch_kwh, ch_cost, 'IN'
            )
            for split in ch_splits:
                EmissionsRecord.objects.create(
                    organization=org,
                    facility=facilities['METER_88319'],
                    ingestion_job=job_hist,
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
                    status='APPROVED',
                    raw_data={'METER_ID': 'METER_88319', 'USAGE_KWH': ch_kwh, 'AMOUNT': ch_cost, 'START_DATE': (target_date - timedelta(days=15)).strftime("%Y-%m-%d")}
                )
                record_count += 1

            # Scope 3 - Travel
            # Exec Flights (JFK -> LHR)
            calc_flight = calculate_flight_emissions('JFK', 'LHR', 'ECONOMY')
            EmissionsRecord.objects.create(
                organization=org,
                facility=None,
                ingestion_job=job_hist,
                source_type='TRAVEL',
                scope=3,
                category='Flights (JFK->LHR)',
                activity_date=target_date,
                raw_quantity=calc_flight['distance_km'],
                raw_unit='KM',
                normalized_quantity=calc_flight['distance_km'],
                normalized_unit='KM',
                emissions_factor=calc_flight['emissions_factor'],
                emissions_factor_source=calc_flight['emissions_factor_source'],
                co2e_kg=calc_flight['co2e_kg'],
                status='APPROVED',
                raw_data={'service_type': 'FLIGHT', 'origin': 'JFK', 'destination': 'LHR', 'cabin_class': 'ECONOMY', 'booking_date': target_date.strftime("%Y-%m-%d")}
            )
            record_count += 1

        job_hist.records_count = record_count
        job_hist.save()

        # 5. Generate Current Ingested jobs containing PENDING items and some Anomaly FLAGS
        # SAP Job with high fuel price anomaly
        job_sap_pending = IngestionJob.objects.create(
            organization=org,
            source_type='SAP',
            filename='sap_goods_issue_may2026.csv',
            status='WARNING',
            records_count=2
        )
        
        # Row 1: Valid Diesel Ingestion
        calc_d = calculate_sap_emissions('DIESEL', 3500, 'L')
        EmissionsRecord.objects.create(
            organization=org,
            facility=facilities['WERKS_1000'],
            ingestion_job=job_sap_pending,
            source_type='SAP',
            scope=1,
            category=calc_d['category'],
            activity_date=today - timedelta(days=5),
            raw_quantity=Decimal('3500'),
            raw_unit='L',
            normalized_quantity=calc_d['normalized_quantity'],
            normalized_unit=calc_d['normalized_unit'],
            emissions_factor=calc_d['emissions_factor'],
            emissions_factor_source=calc_d['emissions_factor_source'],
            co2e_kg=calc_d['co2e_kg'],
            status='PENDING',
            raw_data={'WERKS': 'WERKS_1000', 'MATNR': 'DIESEL', 'MENGE': '3500', 'MEINS': 'L', 'WRBTR': '5250.00', 'BUDAT': (today - timedelta(days=5)).strftime("%Y-%m-%d")}
        )
        
        # Row 2: Anomaly - Cost per unit too high ($12.00/L)
        calc_d_anon = calculate_sap_emissions('DIESEL', 800, 'L')
        EmissionsRecord.objects.create(
            organization=org,
            facility=facilities['WERKS_2000'],
            ingestion_job=job_sap_pending,
            source_type='SAP',
            scope=1,
            category=calc_d_anon['category'],
            activity_date=today - timedelta(days=6),
            raw_quantity=Decimal('800'),
            raw_unit='L',
            normalized_quantity=calc_d_anon['normalized_quantity'],
            normalized_unit=calc_d_anon['normalized_unit'],
            emissions_factor=calc_d_anon['emissions_factor'],
            emissions_factor_source=calc_d_anon['emissions_factor_source'],
            co2e_kg=calc_d_anon['co2e_kg'],
            status='PENDING',
            flagged_suspicious=True,
            suspicious_reason="Fuel cost of 12.00 per L is outside expected range ($0.30 - $5.00).",
            raw_data={'WERKS': 'WERKS_2000', 'MATNR': 'DIESEL', 'MENGE': '800', 'MEINS': 'L', 'WRBTR': '9600.00', 'BUDAT': (today - timedelta(days=6)).strftime("%Y-%m-%d")}
        )

        # Utility Job with Billing Cycle anomaly
        job_util_pending = IngestionJob.objects.create(
            organization=org,
            source_type='UTILITY',
            filename='meter_billing_period_may.csv',
            status='WARNING',
            records_count=2
        )

        # Row 1: Berlin Office - Normal Utility
        ber_splits = calculate_utility_proration(
            (today - timedelta(days=40)).strftime("%Y-%m-%d"),
            (today - timedelta(days=10)).strftime("%Y-%m-%d"),
            8000, 1600, 'DE'
        )
        for split in ber_splits:
            EmissionsRecord.objects.create(
                organization=org,
                facility=facilities['METER_12948'],
                ingestion_job=job_util_pending,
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
                raw_data={'METER_ID': 'METER_12948', 'USAGE_KWH': '8000', 'AMOUNT': '1600', 'START_DATE': (today - timedelta(days=40)).strftime("%Y-%m-%d"), 'END_DATE': (today - timedelta(days=10)).strftime("%Y-%m-%d")}
            )

        # Row 2: Chennai - Long Billing Cycle anomaly (65 days)
        ch_splits_anon = calculate_utility_proration(
            (today - timedelta(days=70)).strftime("%Y-%m-%d"),
            (today - timedelta(days=5)).strftime("%Y-%m-%d"),
            18000, 1440, 'IN'
        )
        for split in ch_splits_anon:
            EmissionsRecord.objects.create(
                organization=org,
                facility=facilities['METER_88319'],
                ingestion_job=job_util_pending,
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
                flagged_suspicious=True,
                suspicious_reason="Billing period is unusually long (66 days).",
                raw_data={'METER_ID': 'METER_88319', 'USAGE_KWH': '18000', 'AMOUNT': '1440', 'START_DATE': (today - timedelta(days=70)).strftime("%Y-%m-%d"), 'END_DATE': (today - timedelta(days=5)).strftime("%Y-%m-%d")}
            )

        # Corporate Travel Job with flight class & fallback airport code anomalies
        job_travel_pending = IngestionJob.objects.create(
            organization=org,
            source_type='TRAVEL',
            filename='API Sync',
            status='WARNING',
            records_count=3
        )

        # Flight 1: NY to LA (First Class) - Policy Alert
        calc_f1 = calculate_flight_emissions('JFK', 'LAX', 'FIRST')
        EmissionsRecord.objects.create(
            organization=org,
            facility=None,
            ingestion_job=job_travel_pending,
            source_type='TRAVEL',
            scope=3,
            category='Flights (JFK->LAX)',
            activity_date=today - timedelta(days=2),
            raw_quantity=calc_f1['distance_km'],
            raw_unit='KM',
            normalized_quantity=calc_f1['distance_km'],
            normalized_unit='KM',
            emissions_factor=calc_f1['emissions_factor'],
            emissions_factor_source=calc_f1['emissions_factor_source'],
            co2e_kg=calc_f1['co2e_kg'],
            status='PENDING',
            flagged_suspicious=True,
            suspicious_reason="Premium travel flight: FIRST class.",
            raw_data={'service_type': 'FLIGHT', 'origin': 'JFK', 'destination': 'LAX', 'cabin_class': 'FIRST', 'booking_date': (today - timedelta(days=2)).strftime("%Y-%m-%d")}
        )

        # Flight 2: London to CDG (Economy) - Valid
        calc_f2 = calculate_flight_emissions('LHR', 'CDG', 'ECONOMY')
        EmissionsRecord.objects.create(
            organization=org,
            facility=None,
            ingestion_job=job_travel_pending,
            source_type='TRAVEL',
            scope=3,
            category='Flights (LHR->CDG)',
            activity_date=today - timedelta(days=3),
            raw_quantity=calc_f2['distance_km'],
            raw_unit='KM',
            normalized_quantity=calc_f2['distance_km'],
            normalized_unit='KM',
            emissions_factor=calc_f2['emissions_factor'],
            emissions_factor_source=calc_f2['emissions_factor_source'],
            co2e_kg=calc_f2['co2e_kg'],
            status='PENDING',
            raw_data={'service_type': 'FLIGHT', 'origin': 'LHR', 'destination': 'CDG', 'cabin_class': 'ECONOMY', 'booking_date': (today - timedelta(days=3)).strftime("%Y-%m-%d")}
        )

        # Flight 3: Flight with unrecognized Airport code fallback
        calc_f3 = calculate_flight_emissions('JFK', 'XYZ', 'BUSINESS') # XYZ coordinates not in dict
        EmissionsRecord.objects.create(
            organization=org,
            facility=None,
            ingestion_job=job_travel_pending,
            source_type='TRAVEL',
            scope=3,
            category='Flights (JFK->XYZ)',
            activity_date=today - timedelta(days=4),
            raw_quantity=calc_f3['distance_km'],
            raw_unit='KM',
            normalized_quantity=calc_f3['distance_km'],
            normalized_unit='KM',
            emissions_factor=calc_f3['emissions_factor'],
            emissions_factor_source=calc_f3['emissions_factor_source'],
            co2e_kg=calc_f3['co2e_kg'],
            status='PENDING',
            flagged_suspicious=True,
            suspicious_reason="Airport codes XYZ not in local database; used 1500km fallback.; Premium travel flight: BUSINESS class.",
            raw_data={'service_type': 'FLIGHT', 'origin': 'JFK', 'destination': 'XYZ', 'cabin_class': 'BUSINESS', 'booking_date': (today - timedelta(days=4)).strftime("%Y-%m-%d")}
        )

        # Ground travel with excessive taxi distance (>500km)
        calc_g = calculate_ground_emissions(620, 'KM', 'TAXI')
        EmissionsRecord.objects.create(
            organization=org,
            facility=None,
            ingestion_job=job_travel_pending,
            source_type='TRAVEL',
            scope=3,
            category='Ground Transport (TAXI)',
            activity_date=today - timedelta(days=3),
            raw_quantity=Decimal('620'),
            raw_unit='KM',
            normalized_quantity=calc_g['normalized_distance_km'],
            normalized_unit='KM',
            emissions_factor=calc_g['emissions_factor'],
            emissions_factor_source=calc_g['emissions_factor_source'],
            co2e_kg=calc_g['co2e_kg'],
            status='PENDING',
            flagged_suspicious=True,
            suspicious_reason="Long-distance ground trip (620 units) should audit for flight alternatives.",
            raw_data={'service_type': 'GROUND', 'distance': '620', 'unit': 'KM', 'vehicle_type': 'TAXI', 'booking_date': (today - timedelta(days=3)).strftime("%Y-%m-%d")}
        )

        self.stdout.write(self.style.SUCCESS("Successfully generated mock ESG data!"))
