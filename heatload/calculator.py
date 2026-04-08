"""
Heat Load Calculator Engine
============================
This module performs steady-state heat load calculations for buildings.
Includes conduction, ventilation, and internal gain calculations.

Units: SI (Watts, meters, Celsius, kg/m³, etc.)
"""

# Constants for air properties (at sea level, 20°C)
AIR_DENSITY = 1.2  # kg/m³
AIR_SPECIFIC_HEAT = 1006  # J/(kg·K)
AIR_THERMAL_CONDUCTIVITY = 0.026  # W/(m·K)


class HeatLoadCalculator:
    """
    Calculates total heat load for a room/building based on:
    - Conduction through walls, windows, roof, floor
    - Ventilation and infiltration
    - Internal gains (people, lighting, equipment)
    """

    def __init__(self):
        """Initialize calculator with default values."""
        pass

    def calculate_conduction(self, surfaces, indoor_temp, outdoor_temp):
        """Transmission Load (Conduction through surfaces)"""
        delta_t = outdoor_temp - indoor_temp
        total_transmission = 0
        for surface in surfaces:
            area = float(surface.get('area', 0))
            u_value = float(surface.get('u_value', 0))
            total_transmission += u_value * area * delta_t
        return total_transmission

    def calculate_infiltration(self, room_volume, ach, indoor_temp_f, outdoor_temp_f, rh_percent):
        """
        Infiltration Load using air changes and enthalpy differences.
        Simplifying for this model: BTU/hr = Vol * ACH * 0.018 * ΔT(F)
        Converts to Watts.
        """
        # BTU/hr = Volume(ft3) * ACH * ΔT(F) * 0.018 (Air Heat Capacity factor)
        # 1 Watt = 3.412 BTU/hr
        room_vol_ft3 = room_volume * 35.3147
        delta_t_f = outdoor_temp_f - indoor_temp_f
        q_btu_hr = room_vol_ft3 * ach * delta_t_f * 0.018
        return (q_btu_hr / 3.412) if q_btu_hr > 0 else 0

    def calculate_product_load(self, weight_kg, sh_above, sh_below, t_in_c, t_final_c, turnaround_kg):
        """
        Product Cooling Load.
        Now expects `turnaround_kg` = product mass processed per day (kg/day).
        Q = m * Cp * ΔT / time
        """
        # Weight processed per day is provided directly in kg/day
        weight_day = float(turnaround_kg or 0)
        
        # Calculate Delta T in Celsius first, then convert the difference to Fahrenheit.
        # This is because the specific heat (Cp) values (sh_above, sh_below) are in Btu/lb·°F.
        # A difference of 1°C is equal to a difference of 1.8°F.
        delta_t_c = t_in_c - t_final_c
        delta_t_f = delta_t_c * 1.8
        
        # BTU/day = weight_lb * Cp * ΔT
        weight_lb = weight_day * 2.20462
        q_btu_day = weight_lb * sh_above * delta_t_f
        
        # Watts = BTU/day / 24 / 3.412
        return q_btu_day / 24 / 3.412 if q_btu_day > 0 else 0

    def calculate_detailed_load(self, data):
        """
        Calculate detailed heat load breakdown.
        """
        # 1. Transmission Load (W)
        surfaces = data.get('surfaces', [])
        indoor_temp = data.get('indoor_temp', 0)
        outdoor_temp = data.get('outdoor_temp', 0)
        transmission = self.calculate_conduction(surfaces, indoor_temp, outdoor_temp)

        # 2. Infiltration Load (W)
        room_vol = data.get('room_volume', 0)
        ach = data.get('air_changes', 0)
        room_temp_f = data.get('room_temp_f', 0)
        # Derive outside temperature (°F) from provided outdoor_temp (°C) if available
        outdoor_temp_c = data.get('outdoor_temp', 0)
        outside_temp_f = (float(outdoor_temp_c) * 9/5) + 32
        rh = data.get('rh_percent', 0)
        infiltration = self.calculate_infiltration(room_vol, ach, room_temp_f, outside_temp_f, rh)

        # 3. Product Cooling Load (W)
        product_weight = data.get('product_weight', 0)
        sh_above = data.get('sh_above', 0)
        sh_below = data.get('sh_below', 0)
        t_in_c = data.get('incoming_temp', 0) # Now in Celsius
        t_final_c = data.get('final_temp', 0)
        turnaround = data.get('daily_turnaround', 0)
        product_load = self.calculate_product_load(product_weight, sh_above, sh_below, t_in_c, t_final_c, turnaround)

        # 4. Internal Electrical Load (W)
        light_load = data.get('light_load', 0)
        motor_load = data.get('motor_load', 0)
        num_people = data.get('num_people', 0)
        internal_electrical = light_load + motor_load + (num_people * 150) # Assoc staff heat

        # 5. Base Total and Safety Factor
        base_total = transmission + infiltration + product_load + internal_electrical
        safety_pct = data.get('safety_factor', 10)
        safety_val = base_total * (safety_pct / 100)
        
        total_w = base_total + safety_val
        total_kw = total_w / 1000

        # Infiltration after applying the safety factor (informational)
        infiltration_after_safety_w = infiltration * (1 + (safety_pct / 100))

        # If a compressor capacity is provided (kW), compute required run-hours/day
        compressor_capacity_kw = data.get('compressor_capacity_kw', 0)
        compressor_run_hours = None
        try:
            if float(compressor_capacity_kw) > 0:
                # kWh required per day = (W * 24) / 1000
                kwh_per_day = (infiltration_after_safety_w * 24) / 1000.0
                compressor_run_hours = kwh_per_day / float(compressor_capacity_kw)
        except Exception:
            compressor_run_hours = None

        return {
            'transmission': round(transmission / 1000, 3) if transmission > 0 else 0,
            'infiltration': round(infiltration / 1000, 3),
            'product': round(product_load / 1000, 3),
            'internal': round(internal_electrical / 1000, 3),
            'safety': round(safety_val / 1000, 3),
            'total_kw': round(total_kw, 2),
            'infiltration_after_safety': round(infiltration_after_safety_w / 1000, 3),
            'compressor_run_hours': round(compressor_run_hours, 2) if compressor_run_hours is not None else None,
            'total_tr': round(total_kw / 3.517, 2) # 1 TR = 3.517 kW
        }


    def calculate_total_heatload(self, surfaces, room_volume, ach, indoor_temp, outdoor_temp,
                                 num_people=0, lighting_watts=0, equipment_watts=0):
        """
        Total heat load calculation (W).
        Used by API and quick calculation methods.
        """
        # 1. Transmission
        transmission = self.calculate_conduction(surfaces, indoor_temp, outdoor_temp)
        
        # 2. Ventilation/Infiltration
        # (Assuming Celsius input, converting to Fahrenheit for the simplified formula)
        indoor_temp_f = (indoor_temp * 9/5) + 32
        outdoor_temp_f = (outdoor_temp * 9/5) + 32
        infiltration = self.calculate_infiltration(room_volume, ach, indoor_temp_f, outdoor_temp_f, 50)
        
        # 3. Internal Load
        # 150W per person (sensible + latent load placeholder)
        internal = lighting_watts + equipment_watts + (num_people * 150)
        
        # 4. Total with 10% safety factor
        base_total = transmission + infiltration + internal
        total = base_total * 1.10
        
        return {
            'conduction': round(transmission, 2),
            'ventilation': round(infiltration, 2),
            'internal': round(internal, 2),
            'total': round(total, 2),
            'total_kw': round(total / 1000, 3)
        }


# Convenience function for quick calculations
def calculate_heatload(surfaces, room_volume, ach, indoor_temp, outdoor_temp,
                       num_people=0, lighting_watts=0, equipment_watts=0):
    """
    Convenience function to calculate heat load without instantiating the class.
    
    Returns:
        dict: Heat load breakdown with 'conduction', 'ventilation', 'internal', 'total' (W)
    """
    calc = HeatLoadCalculator()
    return calc.calculate_total_heatload(surfaces, room_volume, ach,
                                         indoor_temp, outdoor_temp,
                                         num_people, lighting_watts, equipment_watts)
