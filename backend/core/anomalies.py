from decimal import Decimal
from datetime import datetime

def check_sap_anomaly(row_dict):
    """
    Checks SAP MM raw data row for anomalies.
    Input structure:
    {
        'WERKS': '1000',
        'MATNR': 'DIESEL',
        'MENGE': 1200.5,
        'MEINS': 'L',
        'WRBTR': 1800.0,
        'WAERS': 'USD',
        ...
    }
    """
    qty = Decimal(str(row_dict.get('MENGE', 0)))
    unit = str(row_dict.get('MEINS', '')).upper()
    material = str(row_dict.get('MATNR', '')).upper()
    cost = Decimal(str(row_dict.get('WRBTR', 0)))
    
    flags = []
    
    if qty <= 0:
        flags.append("Quantity is zero or negative.")
    
    if cost <= 0:
        flags.append("Cost/value is zero or negative.")
        
    # Cost per unit check
    if qty > 0 and cost > 0:
        cost_per_unit = cost / qty
        if material in ['DIESEL', 'GASOLINE', 'PROPANE']:
            # Expecting fuel cost per liter/gallon between $0.30 and $5.00
            if unit in ['L', 'GAL']:
                if cost_per_unit < Decimal('0.30') or cost_per_unit > Decimal('5.00'):
                    flags.append(f"Fuel cost of {cost_per_unit:.2f} per {unit} is outside expected range ($0.30 - $5.00).")
        elif material == 'NATURAL_GAS':
            # Expecting gas cost per M3/CFT between $0.05 and $3.00
            if cost_per_unit < Decimal('0.05') or cost_per_unit > Decimal('3.00'):
                flags.append(f"Natural gas cost of {cost_per_unit:.2f} per {unit} is outside expected range ($0.05 - $3.00).")

    # Volume check
    if qty > Decimal('100000'):
        flags.append(f"Quantity of {qty} is unusually high (>100,000).")
        
    return len(flags) > 0, "; ".join(flags)

def check_utility_anomaly(row_dict):
    """
    Checks utility portal billing data for anomalies.
    Input structure:
    {
        'METER_ID': 'M-4421',
        'START_DATE': '2026-01-01',
        'END_DATE': '2026-02-01',
        'USAGE_KWH': 15000,
        'AMOUNT': 3200,
        ...
    }
    """
    kwh = Decimal(str(row_dict.get('USAGE_KWH', 0)))
    cost = Decimal(str(row_dict.get('AMOUNT', 0)))
    start_str = row_dict.get('START_DATE')
    end_str = row_dict.get('END_DATE')
    
    flags = []
    
    if kwh <= 0:
        flags.append("Electricity usage (kWh) is zero or negative.")
    if cost <= 0:
        flags.append("Billing amount is zero or negative.")
        
    # Cost per kWh check (typically $0.04 to $0.60 per kWh)
    if kwh > 0 and cost > 0:
        rate = cost / kwh
        if rate < Decimal('0.04') or rate > Decimal('0.60'):
            flags.append(f"Electricity rate of ${rate:.3f}/kWh is outside normal bounds ($0.04 - $0.60/kWh).")
            
    # Billing period check
    if start_str and end_str:
        try:
            start_date = datetime.strptime(start_str, "%Y-%m-%d")
            end_date = datetime.strptime(end_str, "%Y-%m-%d")
            days = (end_date - start_date).days + 1
            if days < 15:
                flags.append(f"Billing period is unusually short ({days} days).")
            elif days > 45:
                flags.append(f"Billing period is unusually long ({days} days).")
        except ValueError:
            flags.append("Invalid date format in billing period.")
            
    return len(flags) > 0, "; ".join(flags)

def check_travel_anomaly(row_dict):
    """
    Checks corporate travel record (flight, hotel, ground) for anomalies.
    Input structure:
    {
        'service_type': 'FLIGHT',
        # Flights
        'origin': 'JFK',
        'destination': 'LHR',
        'cabin_class': 'BUSINESS',
        # Hotel
        'nights': 5,
        'city': 'New York',
        # Ground
        'distance': 150,
        'unit': 'KM',
        'vehicle_type': 'ICE_CAR'
    }
    """
    service_type = str(row_dict.get('service_type', '')).upper()
    flags = []
    
    if service_type == 'FLIGHT':
        cabin = str(row_dict.get('cabin_class', '')).upper()
        if cabin in ['BUSINESS', 'FIRST']:
            flags.append(f"Premium travel flight: {cabin} class.")
        
        origin = str(row_dict.get('origin', '')).upper()
        dest = str(row_dict.get('destination', '')).upper()
        # Check if we triggered airport database fallback
        from core.calculators import AIRPORTS
        if origin not in AIRPORTS or dest not in AIRPORTS:
            missing = []
            if origin not in AIRPORTS: missing.append(origin)
            if dest not in AIRPORTS: missing.append(dest)
            flags.append(f"Airport codes {', '.join(missing)} not in local database; used 1500km fallback.")
            
    elif service_type == 'HOTEL':
        nights = int(row_dict.get('nights', 0))
        if nights <= 0:
            flags.append("Hotel nights count is zero or negative.")
        elif nights > 30:
            flags.append(f"Long-term hotel stay ({nights} nights) exceeds normal travel policy.")
            
    elif service_type == 'GROUND':
        dist = Decimal(str(row_dict.get('distance', 0)))
        if dist <= 0:
            flags.append("Ground distance is zero or negative.")
        elif dist > 500:
            flags.append(f"Long-distance ground trip ({dist} units) should audit for flight alternatives.")
            
    else:
        flags.append(f"Unknown service type: {service_type}")
        
    return len(flags) > 0, "; ".join(flags)
