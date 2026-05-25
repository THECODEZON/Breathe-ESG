import math
from decimal import Decimal
from datetime import datetime, timedelta
from geopy.distance import geodesic

# IATA airport coordinates for business travel distance calculations
AIRPORTS = {
    'JFK': (40.6397, -73.7789),
    'LAX': (33.9416, -118.4085),
    'SFO': (37.6190, -122.3748),
    'ORD': (41.9742, -87.9073),
    'LHR': (51.4700, -0.4543),
    'FRA': (50.0333, 8.5706),
    'CDG': (49.0097, 2.5479),
    'DXB': (25.2532, 55.3657),
    'SIN': (1.3644, 103.9911),
    'SYD': (-33.9461, 151.1772),
    'HND': (35.5494, 139.7798),
    'DEL': (28.5562, 77.1000),
    'BOM': (19.0896, 72.8656),
}

# Unit conversions
CONVERSIONS = {
    # Volume
    ('GAL', 'L'): Decimal('3.78541'),
    ('L', 'L'): Decimal('1.0'),
    ('CFT', 'M3'): Decimal('0.0283168'),
    ('M3', 'M3'): Decimal('1.0'),
    # Mass
    ('LBS', 'KG'): Decimal('0.453592'),
    ('KG', 'KG'): Decimal('1.0'),
    ('MT', 'KG'): Decimal('1000.0'),
    # Distance
    ('MILES', 'KM'): Decimal('1.60934'),
    ('KM', 'KM'): Decimal('1.0'),
}

# Scope 1 - Fuel emission factors (kg CO2e per normalized unit: L or M3)
FUEL_EMISSION_FACTORS = {
    'DIESEL': {
        'factor': Decimal('2.68'), # kg CO2e / Liter
        'source': 'EPA GHG Emission Factors 2024',
        'norm_unit': 'L'
    },
    'GASOLINE': {
        'factor': Decimal('2.31'), # kg CO2e / Liter
        'source': 'EPA GHG Emission Factors 2024',
        'norm_unit': 'L'
    },
    'NATURAL_GAS': {
        'factor': Decimal('1.93'), # kg CO2e / M3
        'source': 'EPA GHG Emission Factors 2024',
        'norm_unit': 'M3'
    },
    'PROPANE': {
        'factor': Decimal('1.51'), # kg CO2e / Liter
        'source': 'EPA GHG Emission Factors 2024',
        'norm_unit': 'L'
    },
    # General procurement (Scope 3 Category 1 - Purchased Goods & Services)
    'STEEL': {
        'factor': Decimal('1.85'), # kg CO2e / KG
        'source': 'DEFRA 2024 Material Factors',
        'norm_unit': 'KG'
    },
    'ALUMINUM': {
        'factor': Decimal('8.90'), # kg CO2e / KG
        'source': 'DEFRA 2024 Material Factors',
        'norm_unit': 'KG'
    }
}

# Scope 2 - Electricity emission factors (kg CO2e / kWh by region)
GRID_EMISSION_FACTORS = {
    'US-EAST': {
        'factor': Decimal('0.380'),
        'source': 'EPA eGRID 2024 (US East)'
    },
    'US-WEST': {
        'factor': Decimal('0.280'),
        'source': 'EPA eGRID 2024 (US West)'
    },
    'DE': {
        'factor': Decimal('0.400'),
        'source': 'German Environment Agency 2024'
    },
    'IN': {
        'factor': Decimal('0.820'),
        'source': 'India Central Electricity Authority 2024'
    },
    'DEFAULT': {
        'factor': Decimal('0.450'),
        'source': 'IEA Global Grid Average 2023'
    }
}

# Scope 3 - Business Travel factors
HOTEL_EMISSION_FACTORS = {
    'US': Decimal('20.4'), # kg CO2e / Room-Night
    'DE': Decimal('15.6'),
    'IN': Decimal('32.1'),
    'DEFAULT': Decimal('20.0')
}

GROUND_EMISSION_FACTORS = {
    'TAXI': Decimal('0.21'), # kg CO2e / km
    'ELECTRIC': Decimal('0.05'),
    'HYBRID': Decimal('0.12'),
    'ICE_CAR': Decimal('0.18')
}

def convert_unit(value, from_unit, to_unit):
    key = (from_unit.upper(), to_unit.upper())
    if key in CONVERSIONS:
        return Decimal(str(value)) * CONVERSIONS[key]
    raise ValueError(f"No unit conversion path found from {from_unit} to {to_unit}")

def calculate_sap_emissions(material, quantity, unit):
    material_clean = material.upper().replace(" ", "_")
    if material_clean not in FUEL_EMISSION_FACTORS:
        # Default material factor if not matched specifically (Scope 3 Category 1)
        material_clean = 'STEEL' # fallback
        
    factor_info = FUEL_EMISSION_FACTORS[material_clean]
    norm_unit = factor_info['norm_unit']
    
    # Try converting unit
    try:
        norm_qty = convert_unit(quantity, unit, norm_unit)
    except ValueError:
        # If conversion fails, use quantity as-is but flag it
        norm_qty = Decimal(str(quantity))
        norm_unit = unit
        
    factor = factor_info['factor']
    co2e = norm_qty * factor
    
    # Scope 1 for fuels, Scope 3 for raw materials
    scope = 1 if material_clean in ['DIESEL', 'GASOLINE', 'NATURAL_GAS', 'PROPANE'] else 3
    category = "Stationary Combustion" if material_clean == 'NATURAL_GAS' else (
        "Mobile Combustion" if material_clean in ['DIESEL', 'GASOLINE', 'PROPANE'] else "Purchased Goods & Services"
    )
    
    return {
        'scope': scope,
        'category': category,
        'normalized_quantity': norm_qty,
        'normalized_unit': norm_unit,
        'emissions_factor': factor,
        'emissions_factor_source': factor_info['source'],
        'co2e_kg': co2e
    }

def calculate_utility_proration(start_date, end_date, total_kwh, total_cost, region):
    """
    Prorates a utility bill that overlaps calendar months.
    Returns a list of dictionaries with split details per month:
    [
        {
            'start_date': date,
            'end_date': date,
            'activity_date': date,
            'kwh': Decimal,
            'cost': Decimal,
            'co2e_kg': Decimal,
            'emissions_factor': Decimal,
            'emissions_factor_source': str
        },
        ...
    ]
    """
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    if isinstance(end_date, str):
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()

    total_days = (end_date - start_date).days + 1
    if total_days <= 0:
        total_days = 1 # avoid zero division

    daily_kwh = Decimal(str(total_kwh)) / Decimal(total_days)
    daily_cost = Decimal(str(total_cost)) / Decimal(total_days)
    
    factor_info = GRID_EMISSION_FACTORS.get(region.upper(), GRID_EMISSION_FACTORS['DEFAULT'])
    factor = factor_info['factor']
    
    splits = []
    current_date = start_date
    
    while current_date <= end_date:
        # Determine end of current month or end of billing period
        year = current_date.year
        month = current_date.month
        
        # Last day of month
        if month == 12:
            last_day_of_month = datetime(year + 1, 1, 1).date() - timedelta(days=1)
        else:
            last_day_of_month = datetime(year, month + 1, 1).date() - timedelta(days=1)
            
        period_end = min(last_day_of_month, end_date)
        days_in_split = (period_end - current_date).days + 1
        
        split_kwh = daily_kwh * Decimal(days_in_split)
        split_cost = daily_cost * Decimal(days_in_split)
        split_co2e = split_kwh * factor
        
        # Activity date is the midpoint of the split period
        midpoint_offset = days_in_split // 2
        activity_date = current_date + timedelta(days=midpoint_offset)
        
        splits.append({
            'start_date': current_date,
            'end_date': period_end,
            'activity_date': activity_date,
            'kwh': split_kwh,
            'cost': split_cost,
            'co2e_kg': split_co2e,
            'emissions_factor': factor,
            'emissions_factor_source': factor_info['source']
        })
        
        current_date = period_end + timedelta(days=1)
        
    return splits

def get_flight_distance(origin, destination):
    """
    Computes geodesic distance between airport codes in km.
    """
    origin = origin.upper().strip()
    destination = destination.upper().strip()
    
    if origin in AIRPORTS and destination in AIRPORTS:
        coords_origin = AIRPORTS[origin]
        coords_dest = AIRPORTS[destination]
        dist_km = geodesic(coords_origin, coords_dest).km
        return Decimal(str(round(dist_km, 2))), False # exact coordinate distance
    else:
        # Standard fallback distance if airport code not in local database
        # (e.g. average domestic or international distance)
        return Decimal('1500.00'), True # fallback = True

def calculate_flight_emissions(origin, destination, cabin_class):
    distance_km, is_fallback = get_flight_distance(origin, destination)
    cabin_class = cabin_class.upper().strip()
    
    # Category thresholds: short haul vs long haul (DEFRA threshold is 3700 km)
    is_long_haul = distance_km >= 3700
    
    # Select factor based on short/long haul and cabin class
    if not is_long_haul:
        # Short Haul
        if cabin_class in ['BUSINESS', 'FIRST']:
            factor = Decimal('0.22')
        else:
            factor = Decimal('0.15') # Economy/Premium
        factor_source = "DEFRA 2024 (Short Haul Business/Economy Flights)"
    else:
        # Long Haul
        if cabin_class == 'FIRST':
            factor = Decimal('0.72')
        elif cabin_class == 'BUSINESS':
            factor = Decimal('0.52')
        elif cabin_class == 'PREMIUM_ECONOMY':
            factor = Decimal('0.29')
        else:
            factor = Decimal('0.18') # Standard Economy
        factor_source = f"DEFRA 2024 (Long Haul {cabin_class.title()} Flights)"
        
    co2e = distance_km * factor
    
    return {
        'distance_km': distance_km,
        'emissions_factor': factor,
        'emissions_factor_source': factor_source,
        'co2e_kg': co2e,
        'is_fallback': is_fallback
    }

def calculate_hotel_emissions(nights, country):
    country = country.upper().strip()
    factor = HOTEL_EMISSION_FACTORS.get(country, HOTEL_EMISSION_FACTORS['DEFAULT'])
    co2e = Decimal(str(nights)) * factor
    
    return {
        'emissions_factor': factor,
        'emissions_factor_source': f"DEFRA 2024 Hotel Stay ({country})",
        'co2e_kg': co2e
    }

def calculate_ground_emissions(distance, unit, vehicle_type):
    vehicle_type = vehicle_type.upper().strip()
    distance_dec = Decimal(str(distance))
    
    try:
        distance_km = convert_unit(distance_dec, unit, 'KM')
    except ValueError:
        distance_km = distance_dec
        
    factor = GROUND_EMISSION_FACTORS.get(vehicle_type, GROUND_EMISSION_FACTORS['ICE_CAR'])
    co2e = distance_km * factor
    
    return {
        'normalized_distance_km': distance_km,
        'emissions_factor': factor,
        'emissions_factor_source': f"DEFRA 2024 Ground Transport ({vehicle_type})",
        'co2e_kg': co2e
    }
