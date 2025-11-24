# Weather Data Fetch Plugin for InfluxDB 3 Core

This plugin fetches weather forecast data from the National Weather Service (NWS) API and stores it in InfluxDB 3 Core.

## Features

- **Scheduled Execution**: Automatically fetches weather data every 15 minutes
- **HTTP Endpoint**: Trigger weather data fetch on-demand via HTTP request
- **Configurable Location**: Support for any NWS grid point
- **Flexible Data Storage**: Stores current and optionally all forecast periods

## Setup

### Plugin File
`/opt/influxdb3/plugins/weather_fetch.py`

### Dependencies
Installed via:
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 install package requests --token <ADMIN_TOKEN>
```

## Triggers Created

### 1. Scheduled Trigger (Every 15 minutes)
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 create trigger \
  --trigger-spec "every:15m" \
  --plugin-filename "weather_fetch.py" \
  --trigger-arguments "grid_point=TOP/31_80" \
  --trigger-arguments "location_name=kansas_location" \
  --database pv3 \
  --token <ADMIN_TOKEN> \
  weather_collector
```

### 2. HTTP Trigger (On-Demand)
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 create trigger \
  --trigger-spec "request:weather" \
  --plugin-filename "weather_fetch.py" \
  --trigger-arguments "grid_point=TOP/31_80" \
  --trigger-arguments "location_name=kansas_location" \
  --database pv3 \
  --token <ADMIN_TOKEN> \
  weather_api
```

## Usage

### Trigger Weather Fetch via HTTP
```bash
curl -X GET "http://localhost:8181/api/v3/engine/weather" \
  -H "Authorization: Bearer <TOKEN>"
```

### Query Weather Data
```bash
# Using InfluxDB CLI
docker exec -it influxdb3-influxdb3-core-1 influxdb3 query \
  --database pv3 \
  --token <TOKEN> \
  "SELECT * FROM weather_forecast ORDER BY time DESC LIMIT 5"

# Or use SQL directly
docker exec -it influxdb3-influxdb3-core-1 influxdb3 query \
  --database pv3 \
  --token <TOKEN> \
  "SELECT location, temperature, humidity, wind_speed, wind_direction, forecast_short FROM weather_forecast ORDER BY time DESC"
```

## Configuration

### Trigger Arguments

| Argument | Description | Example |
|----------|-------------|---------|
| `grid_point` | NWS grid point (use underscore instead of comma) | `TOP/31_80` |
| `location_name` | Friendly name for the location | `kansas_location` |
| `store_all_periods` | Store all forecast periods (optional) | `true` or `false` |

### Finding Your NWS Grid Point

1. Visit https://www.weather.gov/
2. Enter your location
3. Look at the URL - it contains your grid point (e.g., `TOP/31,80`)
4. When using in trigger arguments, replace comma with underscore: `TOP/31_80`

## Data Schema

### Measurement: `weather_forecast`

#### Tags
- `location`: Location name from configuration
- `grid_point`: NWS grid point
- `period_name`: Forecast period name (e.g., "This Afternoon")
- `wind_direction`: Wind direction (N, S, E, W, etc.)
- `forecast_short`: Short forecast description

#### Fields
- `temperature` (int64): Temperature value
- `temperature_unit` (string): Temperature unit (F or C)
- `wind_speed` (int64): Wind speed in mph
- `wind_speed_raw` (string): Raw wind speed string
- `humidity` (int64): Relative humidity percentage
- `dewpoint` (float64): Dewpoint temperature
- `detailed_forecast` (string): Detailed forecast description

### Measurement: `weather_forecast_extended` (optional)

Stores all forecast periods when `store_all_periods=true`

#### Tags
- `location`: Location name
- `grid_point`: NWS grid point  
- `period_name`: Forecast period name
- `period_number`: Period sequence number

#### Fields
- `temperature` (int64): Temperature value
- `temperature_unit` (string): Temperature unit
- `short_forecast` (string): Short forecast description

## Example Queries

### Current Weather
```sql
SELECT 
  location,
  temperature,
  temperature_unit,
  humidity,
  wind_speed,
  wind_direction,
  forecast_short
FROM weather_forecast
ORDER BY time DESC
LIMIT 1
```

### Temperature Trend
```sql
SELECT 
  time,
  temperature,
  humidity
FROM weather_forecast
WHERE location = 'kansas_location'
ORDER BY time DESC
LIMIT 24
```

### Average Temperature by Hour
```sql
SELECT 
  DATE_TRUNC('hour', time) as hour,
  AVG(temperature) as avg_temp,
  AVG(humidity) as avg_humidity
FROM weather_forecast
WHERE time > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour DESC
```

## Monitoring

### Check Plugin Logs
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 query \
  --database _internal \
  --token <TOKEN> \
  "SELECT event_time, log_level, log_text 
   FROM system.processing_engine_logs 
   WHERE trigger_name IN ('weather_api', 'weather_collector')
   ORDER BY event_time DESC 
   LIMIT 20"
```

### View Trigger Status
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 show summary \
  --database pv3 \
  --token <TOKEN>
```

## Troubleshooting

### Plugin Not Writing Data
1. Check logs for errors
2. Verify NWS API is accessible: `curl https://api.weather.gov/gridpoints/TOP/31,80/forecast`
3. Ensure `requests` package is installed
4. Check trigger is enabled

### HTTP Endpoint Not Responding
1. Verify trigger is created: `influxdb3 show summary`
2. Check correct endpoint: `/api/v3/engine/weather`
3. Ensure authentication token is valid

### Data Not Appearing in Queries
1. Wait 1-2 seconds after trigger (WAL flush delay)
2. Check table exists: `SHOW TABLES` in database `pv3`
3. Verify data was written in logs

## API Endpoints

### Weather Fetch (HTTP Trigger)
- **Endpoint**: `http://localhost:8181/api/v3/engine/weather`
- **Method**: GET or POST
- **Headers**: `Authorization: Bearer <TOKEN>`
- **Query Parameters** (optional):
  - `grid_point`: Override grid point
  - `location_name`: Override location name

**Example Response**:
```json
{
  "status": "success",
  "message": "Weather data fetched for kansas_location (TOP/31_80)",
  "grid_point": "TOP/31_80",
  "location": "kansas_location"
}
```

## Notes

- Weather data is fetched from the National Weather Service public API (no API key required)
- The scheduled trigger runs every 15 minutes
- Data includes current conditions plus future forecast periods
- All timestamps are in UTC
- The plugin handles API errors gracefully with logging

## Advanced Usage

### Fetch Data for Multiple Locations

Create additional triggers with different grid points:

```bash
# Location 2
docker exec -it influxdb3-influxdb3-core-1 influxdb3 create trigger \
  --trigger-spec "every:15m" \
  --plugin-filename "weather_fetch.py" \
  --trigger-arguments "grid_point=OKX/33_37" \
  --trigger-arguments "location_name=new_york" \
  --database pv3 \
  --token <TOKEN> \
  weather_collector_ny
```

### Query Multiple Locations
```sql
SELECT 
  location,
  temperature,
  humidity,
  forecast_short
FROM weather_forecast
WHERE location IN ('kansas_location', 'new_york')
ORDER BY time DESC, location
```

## License

This plugin uses the National Weather Service API which is in the public domain.
