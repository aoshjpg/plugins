# InfluxDB 3 Weather Plugin Setup Summary

## ✅ What Was Created

### 1. Database & Authentication
- **Database**: `pv3` 
- **Admin Token**: Created and saved to `/opt/influxdb3/CREDENTIALS.txt`
- **URL**: http://localhost:8181
- **UI Explorer**: http://localhost:8888

### 2. Weather Plugin
- **Location**: `/opt/influxdb3/plugins/weather_fetch.py`
- **Documentation**: `/opt/influxdb3/plugins/WEATHER_PLUGIN_README.md`
- **Data Source**: National Weather Service API (https://api.weather.gov)
- **Current Location**: Kansas (Grid Point: TOP/31,80)

### 3. Triggers

#### Scheduled Trigger: `weather_collector`
- **Frequency**: Every 15 minutes
- **Type**: Scheduled (`every:15m`)
- **Purpose**: Automatic weather data collection

#### HTTP Trigger: `weather_api`
- **Endpoint**: `/api/v3/engine/weather`
- **Type**: On-demand HTTP request
- **Purpose**: Manual weather data fetch

## 🚀 Quick Start

### Fetch Weather Data Now
```bash
curl -X GET "http://localhost:8181/api/v3/engine/weather" \
  -H "Authorization: Bearer apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw"
```

### View Weather Data
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 query \
  --database pv3 \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  "SELECT location, temperature, humidity, wind_speed, forecast_short FROM weather_forecast ORDER BY time DESC LIMIT 5"
```

## 📊 Data Schema

The plugin writes to the `weather_forecast` measurement with:

**Tags:**
- `location` - Location name
- `grid_point` - NWS grid point
- `period_name` - Forecast period
- `wind_direction` - Wind direction
- `forecast_short` - Short forecast

**Fields:**
- `temperature` - Temperature (integer)
- `humidity` - Humidity percentage
- `wind_speed` - Wind speed in mph
- `dewpoint` - Dewpoint temperature
- `detailed_forecast` - Full forecast text

## 📁 File Locations

```
/opt/
├── docker-compose.yml                     # Docker compose configuration
├── influxdb3/
│   ├── CREDENTIALS.txt                    # Auth tokens and quick commands
│   ├── data/                              # InfluxDB data directory
│   └── plugins/
│       ├── weather_fetch.py               # Weather plugin code
│       └── WEATHER_PLUGIN_README.md       # Full plugin documentation
└── influxUI/
    └── config/                            # UI configuration
```

## 🔧 Configuration

### Change Weather Location

1. Find your NWS grid point at https://www.weather.gov/
2. Update trigger with new grid point:

```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 create trigger \
  --trigger-spec "every:1m" \
  --plugin-filename "weather_fetch.py" \
  --trigger-arguments "grid_point=YOUR_GRID_POINT" \
  --trigger-arguments "location_name=your_location_name" \
  --database pv3 \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  weather_collector_new
```

**Note**: Replace commas with underscores in grid points (e.g., `TOP/31,80` → `TOP/31_80`)

## 🔍 Monitoring

### Check Plugin Logs
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 query \
  --database _internal \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  "SELECT event_time, log_level, log_text FROM system.processing_engine_logs WHERE trigger_name = 'weather_api' ORDER BY event_time DESC LIMIT 10"
```

### View Active Triggers
```bash
docker exec -it influxdb3-influxdb3-core-1 influxdb3 show summary \
  --database pv3 \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw
```

## 📈 Example Queries

### Current Weather
```sql
SELECT 
  location,
  temperature,
  humidity,
  wind_speed,
  wind_direction,
  forecast_short,
  time
FROM weather_forecast
ORDER BY time DESC
LIMIT 1
```

### Temperature Over Time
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

### Hourly Averages
```sql
SELECT 
  DATE_TRUNC('hour', time) as hour,
  AVG(temperature) as avg_temp,
  MAX(temperature) as max_temp,
  MIN(temperature) as min_temp
FROM weather_forecast
WHERE time > NOW() - INTERVAL '24 hours'
GROUP BY hour
ORDER BY hour DESC
```

## 🎯 Next Steps

1. **Explore Data in UI**: Visit http://localhost:8888
2. **Set Up Grafana**: Visualize weather trends
3. **Add More Locations**: Create additional triggers for other locations
4. **Create Alerts**: Use plugins to alert on weather conditions
5. **Export Data**: Query and export historical weather data

## 📚 Documentation

- **Full Plugin Docs**: `/opt/influxdb3/plugins/WEATHER_PLUGIN_README.md`
- **Credentials**: `/opt/influxdb3/CREDENTIALS.txt`
- **InfluxDB 3 Docs**: https://docs.influxdata.com/influxdb3/core/
- **NWS API Docs**: https://www.weather.gov/documentation/services-web-api

## ⚠️ Important Notes

- The admin token provides full access - keep it secure!
- Weather data updates every 15 minutes automatically
- NWS API is free and requires no API key
- Container must be running via Portainer (don't use docker-compose up/down)
- Data is persisted in `/opt/influxdb3/data`

## 🆘 Support

If you need help:
1. Check the logs for errors
2. Review the full plugin documentation
3. Verify the NWS API is accessible
4. Ensure containers are running in Portainer

---
**Created**: 2025-11-18  
**Plugin Version**: 1.0  
**InfluxDB**: 3.x Core  
