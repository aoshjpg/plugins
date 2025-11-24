"""
Weather Plugin for InfluxDB 3 Core
Fetches weather data from the National Weather Service API and stores it in InfluxDB
Supports multiple locations from CSV file
"""

import requests
import json
import csv
import os
from datetime import datetime
from pathlib import Path


def read_locations_from_csv(csv_path):
    """
    Read weather locations from CSV file
    
    Returns:
        list: List of dictionaries with location data
    """
    locations = []
    try:
        with open(csv_path, 'r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                locations.append({
                    'location_name': row['location_name'],
                    'grid_point': row['grid_point'],
                    'state': row.get('state', ''),
                    'city': row.get('city', '')
                })
    except Exception as e:
        print(f"Error reading CSV: {e}")
    return locations


def fetch_weather_for_location(influxdb3_local, location_data):
    """
    Fetch weather data for a single location
    
    Args:
        influxdb3_local: InfluxDB local API interface
        location_data: Dictionary with location information
    """
    location_name = location_data['location_name']
    grid_point = location_data['grid_point']
    
    # Convert underscore back to comma for API URL (TOP/31_80 -> TOP/31,80)
    grid_point_api = grid_point.replace('_', ',')
    
    # Construct the API URL
    forecast_url = f"https://api.weather.gov/gridpoints/{grid_point_api}/forecast"
    
    try:
        influxdb3_local.info(f"Fetching weather data from: {forecast_url}")
        
        # Fetch forecast data
        response = requests.get(forecast_url, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract forecast periods
        periods = data.get('properties', {}).get('periods', [])
        
        if not periods:
            influxdb3_local.warn(f"No forecast periods found for {location_name}")
            return False
        
        # Process the current/first forecast period
        current_period = periods[0]
        
        # Extract weather data
        temperature = current_period.get('temperature')
        temperature_unit = current_period.get('temperatureUnit', 'F')
        wind_speed = current_period.get('windSpeed', '0 mph')
        wind_direction = current_period.get('windDirection', 'N')
        short_forecast = current_period.get('shortForecast', '')
        detailed_forecast = current_period.get('detailedForecast', '')
        humidity = current_period.get('relativeHumidity', {}).get('value', 0)
        dewpoint = current_period.get('dewpoint', {}).get('value')
        
        # Parse wind speed (e.g., "10 mph" -> 10)
        try:
            wind_speed_value = int(wind_speed.split()[0]) if wind_speed else 0
        except (ValueError, IndexError):
            wind_speed_value = 0
        
        # Write data to InfluxDB using line protocol
        line = LineBuilder("weather_forecast")
        
        # Add tags
        line.tag("location", location_name)
        line.tag("grid_point", grid_point.replace('/', '_'))
        line.tag("period_name", current_period.get('name', 'Unknown'))
        line.tag("wind_direction", wind_direction)
        line.tag("forecast_short", short_forecast[:50])  # Limit length for tag
        
        # Add optional tags from CSV
        if location_data.get('state'):
            line.tag("state", location_data['state'])
        if location_data.get('city'):
            line.tag("city", location_data['city'])
        
        # Add fields
        if temperature is not None:
            line.int64_field("temperature", int(temperature))
        line.string_field("temperature_unit", temperature_unit)
        line.int64_field("wind_speed", wind_speed_value)
        line.string_field("wind_speed_raw", wind_speed)
        
        if humidity is not None:
            line.int64_field("humidity", int(humidity))
        
        if dewpoint is not None:
            line.float64_field("dewpoint", float(dewpoint))
        
        line.string_field("detailed_forecast", detailed_forecast[:500])  # Limit length
        
        # Write to InfluxDB
        influxdb3_local.write(line)
        
        influxdb3_local.info(
            f"Successfully wrote weather data for {location_name}: {temperature}°{temperature_unit}, "
            f"{wind_speed}, Humidity: {humidity}%, Forecast: {short_forecast}"
        )
        
        return True
        
    except requests.exceptions.RequestException as e:
        influxdb3_local.error(f"Failed to fetch weather data for {location_name}: {str(e)}")
        return False
    except KeyError as e:
        influxdb3_local.error(f"Failed to parse weather data for {location_name} - missing key: {str(e)}")
        return False
    except Exception as e:
        influxdb3_local.error(f"Unexpected error for {location_name}: {str(e)}")
        return False


def process_scheduled_call(influxdb3_local, call_time, args=None):
    """
    Scheduled plugin to fetch weather data for all locations in CSV
    
    Args:
        influxdb3_local: InfluxDB local API interface
        call_time: Timestamp when the trigger was called
        args: Optional arguments passed from trigger configuration
            - csv_path: Path to CSV file (optional, defaults to weather_locations.csv)
    """
    
    # Get CSV path from args or use default
    if args and 'csv_path' in args:
        csv_path = args['csv_path']
    else:
        # Default to same directory as plugin
        csv_path = '/var/lib/influxdb3/plugins/weather_locations.csv'
    
    influxdb3_local.info(f"Starting weather data collection from CSV: {csv_path}")
    
    # Read locations from CSV
    locations = read_locations_from_csv(csv_path)
    
    if not locations:
        influxdb3_local.error(f"No locations found in CSV file: {csv_path}")
        return
    
    influxdb3_local.info(f"Found {len(locations)} locations to process")
    
    # Fetch weather for each location
    success_count = 0
    for location_data in locations:
        if fetch_weather_for_location(influxdb3_local, location_data):
            success_count += 1
    
    influxdb3_local.info(f"Weather collection complete: {success_count}/{len(locations)} successful")


def process_request(influxdb3_local, query_parameters, request_headers, request_body, args=None):
    """
    HTTP request handler to fetch weather on demand for all locations
    
    Query parameters:
        - csv_path: Override CSV file path (optional)
    """
    
    # Get CSV path from query parameters or args
    csv_path = None
    if query_parameters and 'csv_path' in query_parameters:
        csv_path = query_parameters['csv_path'][0]
    elif args and 'csv_path' in args:
        csv_path = args['csv_path']
    else:
        csv_path = '/var/lib/influxdb3/plugins/weather_locations.csv'
    
    influxdb3_local.info(f"HTTP trigger: Starting weather collection from {csv_path}")
    
    # Read locations from CSV
    locations = read_locations_from_csv(csv_path)
    
    if not locations:
        return {
            "status": "error",
            "message": f"No locations found in CSV file: {csv_path}"
        }
    
    # Fetch weather for each location
    success_count = 0
    failed_locations = []
    
    for location_data in locations:
        if fetch_weather_for_location(influxdb3_local, location_data):
            success_count += 1
        else:
            failed_locations.append(location_data['location_name'])
    
    return {
        "status": "success" if success_count > 0 else "error",
        "message": f"Weather data fetched for {success_count}/{len(locations)} locations",
        "total_locations": len(locations),
        "successful": success_count,
        "failed": len(failed_locations),
        "failed_locations": failed_locations,
        "csv_path": csv_path
    }
