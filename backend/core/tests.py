from django.test import TestCase
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import date
from core.models import Organization, Facility, IngestionJob, EmissionsRecord, AuditLog
from core.calculators import (
    convert_unit, 
    calculate_sap_emissions, 
    calculate_utility_proration, 
    calculate_flight_emissions
)
from core.anomalies import check_sap_anomaly, check_utility_anomaly, check_travel_anomaly

class ESGCalculatorsTestCase(TestCase):
    def test_unit_conversions(self):
        # 10 Gallons should equal 37.8541 Liters
        self.assertAlmostEqual(float(convert_unit(10, 'GAL', 'L')), 37.8541, places=3)
        # 100 Cubic Feet should equal 2.83168 Cubic Meters
        self.assertAlmostEqual(float(convert_unit(100, 'CFT', 'M3')), 2.83168, places=3)

    def test_sap_emissions(self):
        # 1000 Liters of Diesel (factor 2.68) = 2680 kg CO2e
        calc = calculate_sap_emissions('DIESEL', 1000, 'L')
        self.assertEqual(calc['scope'], 1)
        self.assertEqual(calc['normalized_unit'], 'L')
        self.assertEqual(calc['co2e_kg'], Decimal('2680.00'))

    def test_utility_proration(self):
        # 30 day bill spanning Jan 15 to Feb 13
        # Total consumption = 3000 kWh, cost = $600
        # Jan splits: 17 days (Jan 15 to Jan 31) -> 1700 kWh, $340
        # Feb splits: 13 days (Feb 1 to Feb 13) -> 1300 kWh, $260
        splits = calculate_utility_proration('2026-01-15', '2026-02-13', 3000, 600, 'US-EAST')
        self.assertEqual(len(splits), 2)
        
        # Check first split (Jan)
        self.assertEqual(splits[0]['start_date'], date(2026, 1, 15))
        self.assertEqual(splits[0]['end_date'], date(2026, 1, 31))
        self.assertAlmostEqual(float(splits[0]['kwh']), 1700.0)
        self.assertAlmostEqual(float(splits[0]['cost']), 340.0)
        # US-EAST factor is 0.380. 1700 * 0.380 = 646.0 kg
        self.assertAlmostEqual(float(splits[0]['co2e_kg']), 646.0)

        # Check second split (Feb)
        self.assertEqual(splits[1]['start_date'], date(2026, 2, 1))
        self.assertEqual(splits[1]['end_date'], date(2026, 2, 13))
        self.assertAlmostEqual(float(splits[1]['kwh']), 1300.0)
        self.assertAlmostEqual(float(splits[1]['cost']), 260.0)

    def test_flight_emissions(self):
        # Flight from JFK to LHR (Long haul economy)
        calc = calculate_flight_emissions('JFK', 'LHR', 'ECONOMY')
        # Geodesic distance LHR to JFK is around 5570 km
        self.assertTrue(calc['distance_km'] > 5500)
        self.assertEqual(float(calc['emissions_factor']), 0.18) # long haul economy
        self.assertFalse(calc['is_fallback'])

class ESGAnomaliesTestCase(TestCase):
    def test_sap_anomalies(self):
        # Normal record
        normal_row = {'WERKS': '1000', 'MATNR': 'DIESEL', 'MENGE': '100', 'MEINS': 'L', 'WRBTR': '150.00'}
        is_suspicious, reason = check_sap_anomaly(normal_row)
        self.assertFalse(is_suspicious)
        
        # Cost anomaly ($20/L is extremely high)
        bad_row = {'WERKS': '1000', 'MATNR': 'DIESEL', 'MENGE': '100', 'MEINS': 'L', 'WRBTR': '2000.00'}
        is_suspicious, reason = check_sap_anomaly(bad_row)
        self.assertTrue(is_suspicious)
        self.assertIn("outside expected range", reason)

    def test_utility_anomalies(self):
        # Long billing period
        bad_row = {'METER_ID': 'M-01', 'START_DATE': '2026-01-01', 'END_DATE': '2026-02-28', 'USAGE_KWH': '1000', 'AMOUNT': '150'}
        is_suspicious, reason = check_utility_anomaly(bad_row)
        self.assertTrue(is_suspicious)
        self.assertIn("billing period is unusually long", reason.lower())

    def test_travel_anomalies(self):
        # Business/First class flight
        bad_row = {'service_type': 'FLIGHT', 'origin': 'JFK', 'destination': 'LHR', 'cabin_class': 'FIRST'}
        is_suspicious, reason = check_travel_anomaly(bad_row)
        self.assertTrue(is_suspicious)
        self.assertIn("FIRST class", reason)

