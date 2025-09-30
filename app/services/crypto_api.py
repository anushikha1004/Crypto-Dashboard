import httpx
from typing import Dict, Any, List
import time
from datetime import datetime, timedelta
from .cache import get_cached_data, set_cached_data 
from .exceptions import APIFetchError 
from app.db import get_historical_prices_from_db, save_historical_prices 
from .cache import get_cached_data, set_cached_data 

DEFILLAMA_BASE_URL = "https://api.llama.fi"
COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"

LATEST_PRICE_CACHE_TTL = 60

COIN_ID_MAP = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
}
#function for TVL fetching with retries
async def _fetch_tvl_with_retries(protocol_name: str, max_retries: int = 3) -> Dict[str, Any]:
    url = f"{DEFILLAMA_BASE_URL}/protocol/{protocol_name.lower()}"
    last_error_detail = ""

    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                current_tvl = data.get('tvl') 
                if not current_tvl:
                    current_tvl = data.get('currentChainTvls', {}).get('Total', None)

                #handle list structure
                if isinstance(current_tvl, list) and len(current_tvl) > 0:
                    current_tvl = current_tvl[-1]
                elif isinstance(current_tvl, list) and len(current_tvl) == 0:
                    current_tvl = None

                #Handle dictionary structure
                if isinstance(current_tvl, dict):
                    current_tvl = current_tvl.get('totalLiquidityUSD') or current_tvl.get('usd') or None

                if current_tvl is None or (isinstance(current_tvl, (int, float)) and current_tvl <= 0):
                    raise APIFetchError(f"Protocol '{protocol_name}' found, but no valid TVL value was extracted.")

                try:
                    tvl_value = float(current_tvl)
                except (ValueError, TypeError) as e:
                    raise APIFetchError(f"TVL value is not a valid number after extraction: {current_tvl}") from e

                tvl_value = float(current_tvl)

                tvl_data = {
                    "protocol": data.get("name", protocol_name),
                    "tvl_usd": str(tvl_value),
                    "description": data.get("description", "TVL data fetched successfully.")
                }
                
                return tvl_data

        except httpx.HTTPStatusError as e:
            last_error_detail = f"API failed with status code {e.response.status_code} for {url}. Response: {e.response.text[:100]}..."
        except httpx.RequestError as e:
            last_error_detail = f"Network/Connection error on attempt {attempt + 1}: {e}"
        except APIFetchError as e:
            raise e
        except Exception as e:
            last_error_detail = f"Unexpected error on attempt {attempt + 1}: {type(e).__name__}: {e}"

        if attempt < max_retries - 1:
            time.sleep(2 ** attempt)

    raise APIFetchError(f"Failed to fetch TVL for '{protocol_name}' after {max_retries} attempts. Last error: {last_error_detail}")


#main tvl function
async def fetch_tvl(protocol_name: str) -> Dict[str, Any]:
    cache_key = f"tvl_{protocol_name}"
    cached_data = get_cached_data(cache_key)
    if cached_data:
        return cached_data
    
    try:
        data = await _fetch_tvl_with_retries(protocol_name)
        set_cached_data(cache_key, data)
        return data
    except APIFetchError as e:
        if ('-v3' in protocol_name.lower() or '-v2' in protocol_name.lower()):
            base_slug = protocol_name.rsplit('-', 1)[0]
            try:
                data = await _fetch_tvl_with_retries(base_slug)
                set_cached_data(cache_key, data)
                data['protocol'] = f"{data['protocol']} (Fallback from {protocol_name})"
                return data
            except APIFetchError as fallback_e:
                raise APIFetchError(f"Both '{protocol_name}' and fallback '{base_slug}' failed. Detail: {fallback_e}") from fallback_e
        raise e


#latest fetch price function
async def fetch_latest_price(symbol: str) -> Dict[str, Any]:
    symbol_upper = symbol.upper()
    cache_key = f"latest_price:{symbol_upper}"
    cached_data = get_cached_data(cache_key)
    if cached_data:
        return cached_data

    #Handle Mock Price
    if symbol_upper == "CUSD":
        current_time = int(time.time())
        mock_price = {
            "symbol": symbol_upper,
            "price_usd": 1.0000 + (time.time() % 0.005) - 0.0025, # A little variance around $1
            "timestamp": current_time,
            "source": "Mock (Internal)"
        }
        set_cached_data(cache_key, mock_price, LATEST_PRICE_CACHE_TTL)
        return mock_price


    #Fetch from External API (CoinGecko)
    coin_id = COIN_ID_MAP.get(symbol_upper)
    if not coin_id:
        raise APIFetchError(f"CoinGecko ID not found for symbol '{symbol_upper}'.")

    url = f"{COINGECKO_BASE_URL}/simple/price"
    
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                url,
                params={
                    "ids": coin_id,
                    "vs_currencies": "usd"
                }
            )
            response.raise_for_status() 
            data = response.json()

            price = data.get(coin_id, {}).get('usd')
            if price is None:
                raise APIFetchError(f"No price data found for {coin_id}.")

            latest_price = {
                "symbol": symbol_upper,
                "price_usd": round(price, 8),
                "timestamp": int(time.time()),
                "source": "CoinGecko"
            }
            set_cached_data(cache_key, latest_price, LATEST_PRICE_CACHE_TTL)

            return latest_price

    except httpx.HTTPStatusError as e:
        raise APIFetchError(f"CoinGecko API failed with status code {e.response.status_code}. Detail: {e.response.text}")
    except Exception as e:
        raise APIFetchError(f"API request failed: {e}")

async def fetch_historical_prices(symbol: str) -> List[Dict[str, Any]]:
    symbol_upper = symbol.upper()
    coin_id = COIN_ID_MAP.get(symbol_upper)
    
    if not coin_id:
        raise APIFetchError(f"CoinGecko ID not found for symbol '{symbol_upper}'.")

    #check database cache
    db_data = get_historical_prices_from_db(symbol)
    
    #Define freshness check
    one_hour_ago = int((datetime.now() - timedelta(hours=1)).timestamp())
    
    if db_data:
        latest_db_timestamp = db_data[-1]['timestamp']
        if latest_db_timestamp > one_hour_ago:
            return db_data

    #Fetch from External API
    url = f"{COINGECKO_BASE_URL}/coins/{coin_id}/market_chart"
    
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                url,
                params={
                    "vs_currency": "usd",
                    "days": 7
                }
            )
            response.raise_for_status()
            data = response.json()

            prices_data = data.get('prices', [])
            
            if not prices_data:
                raise APIFetchError(f"No historical price data found for {coin_id}.")

            historical_list = []
            for timestamp_ms, price in prices_data:
                timestamp_s = int(timestamp_ms / 1000) 
                
                historical_list.append({
                    "timestamp": timestamp_s,
                    "price_usd": round(price, 8) 
                })
            save_historical_prices(symbol, historical_list)
            
            return historical_list

    except httpx.HTTPStatusError as e:
        if db_data:
            print(f"Warning: API failed, returning stale data from DB for {symbol}")
            return db_data
        raise APIFetchError(f"CoinGecko API failed with status code {e.response.status_code}. Detail: {e.response.text}")