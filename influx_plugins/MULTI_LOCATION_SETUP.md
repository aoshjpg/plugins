# Multi-Location Weather Plugin Setup

## ✅ Overview

The weather plugin now supports **multiple locations** via a CSV file! Weather data is automatically fetched for all locations in the CSV.

### Current Setup:
- **5 Locations**: Kansas, Chicago, Miami, Seattle, Denver
- **Scheduled**: Every 15 minutes
- **HTTP Trigger**: On-demand fetch for all locations
- **CSV File**: `/opt/influxdb3/plugins/weather_locations.csv`

## 📍 Locations CSV Format

**File**: `/opt/influxdb3/plugins/weather_locations.csv`

```csv
location_name,grid_point,state,city
kansas_location,TOP/31_80,Kansas,Manhattan
chicago_location,LOT/76_73,Illinois,Chicago
miami_location,MFL/110_50,Florida,Miami
seattle_location,SEW/124_67,Washington,Seattle
denver_location,BOU/62_61,Colorado,Denver
```

### CSV Columns:
- **location_name** (required): Unique identifier for the location
- **grid_point** (required): NWS grid point with underscore (e.g., `TOP/31_80`)
- **state** (optional): State name (added as tag)
- **city** (optional): City name (added as tag)

## 🚀 Quick Test

### Fetch Weather for All Locations
```bash
curl -s http://localhost:8181/api/v3/engine/weather \
  -H "Authorization: Bearer apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw" | jq
```

**Expected Response:**
```json
{
  "status": "success",
  "message": "Weather data fetched for 5/5 locations",
  "total_locations": 5,
  "successful": 5,
  "failed": 0,
  "failed_locations": [],
  "csv_path": "/var/lib/influxdb3/plugins/weather_locations.csv"
}
```

### View All Location Data
```bash
docker exec influxdb3-influxdb3-core-1 influxdb3 query \
  --database pv3 \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  "SELECT location, city, state, temperature, humidity, wind_speed, forecast_short FROM weather_forecast ORDER BY time DESC LIMIT 10"
```

## 🔧 Adding/Editing Locations

### 1. Edit the CSV File
```bash
nano /opt/influxdb3/plugins/weather_locations.csv
```

### 2. Add a New Location
Find your NWS grid point at https://www.weather.gov/, then add a line:
```csv
new_location,GRID/XX_YY,State,City
```

**Example** (Adding Los Angeles):
```csv
la_location,LOX/154_45,California,Los Angeles
```

### 3. Save and Test
The next scheduled run (or HTTP trigger) will automatically include the new location!

## 📊 Enhanced Data Schema

### Measurement: `weather_forecast`

#### Tags (for filtering/grouping)
- `location` - Location name from CSV
- `city` - City name (from CSV)
- `state` - State name (from CSV)
- `grid_point` - NWS grid point
- `period_name` - Forecast period
- `wind_direction` - Wind direction
- `forecast_short` - Short forecast

#### Fields (for values/metrics)
- `temperature` (int64)
- `humidity` (int64)
- `wind_speed` (int64)
- `dewpoint` (float64)
- `temperature_unit` (string)
- `wind_speed_raw` (string)
- `detailed_forecast` (string)

## 📈 Example Queries

### Compare Temperature Across All Cities
```sql
SELECT 
  location,
  city,
  state,
  temperature,
  time
FROM weather_forecast
WHERE time = (SELECT MAX(time) FROM weather_forecast)
ORDER BY temperature DESC
```

### Warmest and Coldest Cities
```sql
SELECT 
  city,
  MAX(temperature) as max_temp,
  MIN(temperature) as min_temp,
  AVG(temperature) as avg_temp
FROM weather_forecast
WHERE time > NOW() - INTERVAL '24 hours'
GROUP BY city
ORDER BY avg_temp DESC
```

### Temperature by State
```sql
SELECT 
  state,
  AVG(temperature) as avg_temp,
  COUNT(*) as readings
FROM weather_forecast
WHERE time > NOW() - INTERVAL '1 hour'
GROUP BY state
ORDER BY avg_temp DESC
```

### Current Weather Dashboard
```sql
SELECT 
  city,
  state,
  temperature,
  humidity,
  wind_speed,
  forecast_short
FROM weather_forecast
WHERE time > NOW() - INTERVAL '30 minutes'
ORDER BY time DESC, city
```

### Track Specific City Over Time
```sql
SELECT 
  time,
  temperature,
  humidity,
  forecast_short
FROM weather_forecast
WHERE city = 'Chicago'
ORDER BY time DESC
LIMIT 96  -- Last 24 hours at 15-min intervals
```

## 🔍 Finding NWS Grid Points

### Method 1: Using weather.gov
1. Go to https://www.weather.gov/
2. Enter your location
3. Look at the URL: `https://forecast.weather.gov/MapClick.php?lat=XX.XX&lon=-YY.YY`
4. Use the lat/lon to find the grid point on the forecast page

### Method 2: Using NWS API
```bash
# Get grid point for coordinates (example: Chicago)
curl "https://api.weather.gov/points/41.8781,-87.6298" | jq '.properties.gridId, .properties.gridX, .properties.gridY'
```

Result: `LOT`, `76`, `73` → Grid Point: `LOT/76_73`

### Popular Cities Grid Points:
```csv
New York, NY: OKX/33_37
Los Angeles, CA: LOX/154_45
Houston, TX: HGX/63_106
Phoenix, AZ: PSR/158_77
Philadelphia, PA: PHI/49_75
San Antonio, TX: EWX/155_92
San Diego, CA: SGX/57_42
Dallas, TX: FWD/78_117
San Jose, CA: MTR/89_105
Austin, TX: EWX/158_101
```

## 🎛️ Active Triggers

### Scheduled Trigger: `weather_multi_location`
- **Runs**: Every 15 minutes
- **Fetches**: All locations in CSV
- **Created**:
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 create trigger \
  --trigger-spec "every:15m" \
  --plugin-filename "weather_fetch.py" \
  --database pv3 \
  --token <TOKEN> \
  weather_multi_location
```

### HTTP Trigger: `weather_http`
- **Endpoint**: `/api/v3/engine/weather`
- **On-Demand**: Fetch all locations instantly
- **Created**:
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 create trigger \
  --trigger-spec "request:weather" \
  --plugin-filename "weather_fetch.py" \
  --database pv3 \
  --token <TOKEN> \
  weather_http
```

## 🔄 How It Works

1. **CSV is Read**: Plugin reads `/var/lib/influxdb3/plugins/weather_locations.csv` (container path)
2. **Each Location Processed**: Plugin loops through each location in the CSV
3. **API Called**: Fetches data from NWS API for each grid point
4. **Data Written**: Each location's data is written to InfluxDB with appropriate tags
5. **Logs Updated**: Success/failure logged for each location

## 🛠️ Troubleshooting

### Check Logs
```bash
docker exec influxdb3-influxdb3-core-1 influxdb3 query \
  --database _internal \
  --token <TOKEN> \
  "SELECT event_time, log_level, log_text FROM system.processing_engine_logs WHERE trigger_name = 'weather_http' ORDER BY event_time DESC LIMIT 20"
```

### Verify CSV is Accessible
```bash
docker exec influxdb3-influxdb3-core-1 cat /var/lib/influxdb3/plugins/weather_locations.csv
```

### Test Single Location
Edit CSV to have only one location, trigger manually, check logs

### Common Issues
- **"No locations found"**: CSV path wrong or file empty
- **Failed locations in response**: Invalid grid point or NWS API issue
- **No data for some cities**: Check grid point is correct

## 📝 Notes

- Weather updates every 15 minutes (customizable)
- NWS API is free, no API key needed
- CSV changes take effect on next trigger
- Each location fetch is independent (one failure doesn't stop others)
- Old location names remain in database (query specific locations)

## 🎯 Next Steps

1. **Visualize in Grafana**: Create dashboards comparing all cities
2. **Add Alerts**: Trigger on temperature thresholds
3. **Export Data**: Historical weather analysis
4. **More Locations**: Add your favorite cities
5. **Custom Intervals**: Change from 15m to desired frequency

---
**Last Updated**: 2025-11-18  
**Plugin Version**: 2.0 (Multi-Location)  
**Active Locations**: 5
