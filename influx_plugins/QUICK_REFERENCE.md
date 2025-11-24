# 🌤️ Multi-Location Weather Plugin - Quick Reference

## ✅ Current Setup

**✓** Database: `pv3`  
**✓** Locations: 5 cities (Kansas, Chicago, Miami, Seattle, Denver)  
**✓** Auto-fetch: Every 15 minutes  
**✓** CSV File: `/opt/influxdb3/plugins/weather_locations.csv`  
**✓** Triggers: Active and working

---

## 🚀 Quick Commands

### Fetch Weather Now (All Locations)
```bash
curl -s http://localhost:8181/api/v3/engine/weather \
  -H "Authorization: Bearer apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw" | jq
```

### View Current Weather (All Cities)
```bash
docker exec influxdb3-influxdb3-core-1 influxdb3 query --database pv3 \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  "SELECT city, state, temperature, humidity, wind_speed, forecast_short FROM weather_forecast WHERE time > NOW() - INTERVAL '30 minutes' ORDER BY temperature DESC"
```

### Compare Temperatures
```bash
docker exec influxdb3-influxdb3-core-1 influxdb3 query --database pv3 \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  "SELECT city, temperature, forecast_short FROM weather_forecast WHERE time > NOW() - INTERVAL '1 hour' ORDER BY temperature DESC LIMIT 5"
```

---

## 📍 Adding New Locations

### Step 1: Find Grid Point
Visit https://www.weather.gov/ and enter your location

### Step 2: Edit CSV
```bash
nano /opt/influxdb3/plugins/weather_locations.csv
```

### Step 3: Add Line
```csv
location_name,grid_point,state,city
portland_location,PQR/142_112,Oregon,Portland
```

**Important**: Use underscore in grid point (e.g., `PQR/142_112` not `PQR/142,112`)

### Step 4: Test
```bash
curl -s http://localhost:8181/api/v3/engine/weather \
  -H "Authorization: Bearer apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw" | jq
```

---

## 📊 Current Locations

| City | State | Grid Point |
|------|-------|------------|
| Manhattan | Kansas | TOP/31,80 |
| Chicago | Illinois | LOT/76,73 |
| Miami | Florida | MFL/110,50 |
| Seattle | Washington | SEW/124,67 |
| Denver | Colorado | BOU/62,61 |

---

## 🔍 Useful Queries

### Hottest City Right Now
```sql
SELECT city, temperature, forecast_short 
FROM weather_forecast 
WHERE time > NOW() - INTERVAL '30 minutes' 
ORDER BY temperature DESC 
LIMIT 1
```

### Coldest City Right Now
```sql
SELECT city, temperature, forecast_short 
FROM weather_forecast 
WHERE time > NOW() - INTERVAL '30 minutes' 
ORDER BY temperature ASC 
LIMIT 1
```

### All Cities Summary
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
ORDER BY temperature DESC
```

### Temperature Trend for One City
```sql
SELECT 
  time,
  temperature,
  humidity
FROM weather_forecast
WHERE city = 'Chicago'
ORDER BY time DESC
LIMIT 50
```

---

## 🎯 Files

- **Plugin Code**: `/opt/influxdb3/plugins/weather_fetch.py`
- **Locations CSV**: `/opt/influxdb3/plugins/weather_locations.csv`
- **Full Docs**: `/opt/influxdb3/plugins/MULTI_LOCATION_SETUP.md`
- **Credentials**: `/opt/influxdb3/CREDENTIALS.txt`

---

## 🔄 Active Triggers

| Name | Type | Frequency | Purpose |
|------|------|-----------|---------|
| `weather_multi_location` | Scheduled | Every 15 min | Auto-fetch all locations |
| `weather_http` | HTTP | On-demand | Manual trigger via API |

---

## 🆘 Troubleshooting

### No data for a location?
- Check grid point in CSV is correct
- Verify grid point format uses underscore: `ABC/12_34`
- Test API: `curl "https://api.weather.gov/gridpoints/ABC/12,34/forecast"`

### CSV not found?
```bash
# Check if file exists in container
docker exec influxdb3-influxdb3-core-1 ls -la /var/lib/influxdb3/plugins/
```

### View logs
```bash
docker exec influxdb3-influxdb3-core-1 influxdb3 query --database _internal \
  --token apiv3_aC11SvKW_3sro-cRBIkZUrNKddLYP3Wzp3IXoUxDpEXo1oXUQu_5TS0tGDpy7SCxmtjw9WN6-ikd-3oui2KvLw \
  "SELECT event_time, log_level, log_text FROM system.processing_engine_logs WHERE trigger_name = 'weather_http' ORDER BY event_time DESC LIMIT 10"
```

---

## 🌐 Popular City Grid Points

```csv
New York,OKX/33_37
Los Angeles,LOX/154_45
Houston,HGX/63_106
Phoenix,PSR/158_77
Boston,BOX/70_89
Atlanta,FFC/48_87
Dallas,FWD/78_117
San Francisco,MTR/85_105
Las Vegas,VEF/116_92
Portland,PQR/142_112
```

---

**✨ Tip**: Weather data auto-updates every 15 minutes. No need to manually trigger unless you want immediate updates!

**📖 Full Documentation**: See `/opt/influxdb3/plugins/MULTI_LOCATION_SETUP.md`
