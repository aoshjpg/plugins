"""
Cryptocurrency Price Fetcher Plugin for InfluxDB 3
Fetches real-time cryptocurrency prices from CoinGecko API

Supports:
- Scheduled trigger: Runs periodically to fetch prices
- HTTP trigger: On-demand fetching via HTTP endpoint
- CSV configuration: Multiple coins from crypto_coins.csv
"""

import requests
import csv
from datetime import datetime
from pathlib import Path

# API endpoint - CoinGecko free API
COINGECKO_API = "https://api.coingecko.com/api/v3/simple/price"

def read_coins_from_csv():
    """Read cryptocurrency list from CSV file"""
    csv_path = Path("/var/lib/influxdb3/plugins/crypto_coins.csv")
    
    coins = []
    try:
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                coins.append({
                    'coin_id': row['coin_id'].strip(),
                    'name': row['name'].strip(),
                    'symbol': row['symbol'].strip().upper()
                })
        return coins
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return []

def fetch_crypto_prices(coin_ids):
    """
    Fetch current prices for multiple cryptocurrencies
    
    Args:
        coin_ids: List of CoinGecko coin IDs (e.g., ['bitcoin', 'ethereum'])
    
    Returns:
        dict: Price data for each coin
    """
    try:
        # Build the API request
        ids_param = ','.join(coin_ids)
        params = {
            'ids': ids_param,
            'vs_currencies': 'usd',
            'include_24hr_change': 'true',
            'include_market_cap': 'true',
            'include_24hr_vol': 'true'
        }
        
        response = requests.get(COINGECKO_API, params=params, timeout=10)
        response.raise_for_status()
        
        return response.json()
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching crypto prices: {e}")
        return None

def write_crypto_data(influxdb3_local, coin_info, price_data):
    """
    Write cryptocurrency data to InfluxDB using LineBuilder
    
    Args:
        influxdb3_local: InfluxDB local API interface
        coin_info: Dict with coin_id, name, symbol
        price_data: Dict with price, market_cap, volume, change data
    """
    coin_id = coin_info['coin_id']
    
    if coin_id not in price_data:
        influxdb3_local.warn(f"No price data for {coin_id}")
        return False
    
    data = price_data[coin_id]
    
    # Build tags
    tags = {
        'coin_id': coin_id,
        'name': coin_info['name'],
        'symbol': coin_info['symbol']
    }
    
    # Build fields
    fields = {
        'price_usd': float(data.get('usd', 0)),
        'market_cap_usd': float(data.get('usd_market_cap', 0)),
        'volume_24h_usd': float(data.get('usd_24h_vol', 0)),
        'change_24h_percent': float(data.get('usd_24h_change', 0))
    }
    
    try:
        # Use LineBuilder directly (injected by InfluxDB)
        line = LineBuilder("crypto_prices")
        
        # Add all tags
        for key, value in tags.items():
            line.tag(key, str(value))
        
        # Add all fields
        line.float64_field('price_usd', fields['price_usd'])
        line.float64_field('market_cap_usd', fields['market_cap_usd'])
        line.float64_field('volume_24h_usd', fields['volume_24h_usd'])
        line.float64_field('change_24h_percent', fields['change_24h_percent'])
        
        # Write to database
        influxdb3_local.write(line)
        
        influxdb3_local.info(f"✓ {coin_info['symbol']}: ${fields['price_usd']:.2f} ({fields['change_24h_percent']:+.2f}%)")
        return True
        
    except Exception as e:
        influxdb3_local.error(f"Error writing data for {coin_id}: {e}")
        return False

def process_scheduled_call(influxdb3_local, call_time, args=None):
    """
    Main function for scheduled trigger
    Fetches prices for all coins in CSV
    
    Args:
        influxdb3_local: InfluxDB local API interface
        call_time: Timestamp when the trigger was called
        args: Optional arguments from trigger configuration
    """
    influxdb3_local.info("=== Crypto Price Fetch Started ===")
    influxdb3_local.info(f"Time: {datetime.now().isoformat()}")
    
    # Read coins from CSV
    coins = read_coins_from_csv()
    
    if not coins:
        influxdb3_local.error("No coins found in CSV")
        return
    
    influxdb3_local.info(f"Fetching prices for {len(coins)} cryptocurrencies...")
    
    # Extract coin IDs for API request
    coin_ids = [coin['coin_id'] for coin in coins]
    
    # Fetch prices for all coins in one API call
    price_data = fetch_crypto_prices(coin_ids)
    
    if not price_data:
        influxdb3_local.error("Failed to fetch price data from API")
        return
    
    # Write data for each coin
    successful = 0
    for coin in coins:
        if write_crypto_data(influxdb3_local, coin, price_data):
            successful += 1
    
    influxdb3_local.info(f"=== Completed: {successful}/{len(coins)} coins updated ===")

def process_request(influxdb3_local, query_parameters, request_headers, request_body, args=None):
    """
    HTTP trigger handler
    Accepts GET requests to fetch crypto prices on-demand
    
    Args:
        influxdb3_local: InfluxDB local API interface
        query_parameters: Query parameters from the HTTP request
        request_headers: HTTP request headers
        request_body: HTTP request body
        args: Optional arguments from trigger configuration
    """
    influxdb3_local.info("=== HTTP Crypto Price Fetch ===")
    
    # Call the same function as scheduled trigger
    process_scheduled_call(influxdb3_local, datetime.now(), args)
    
    return {
        "status": 200,
        "body": {"status": "success", "message": "Crypto prices fetched"}
    }
