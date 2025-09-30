This document provides sample output from the live FastAPI server to demonstrate the functionality of the REST API, WebSocket connection, and caching mechanism.


## REST API Output
1.Endpoint: `/tvl/aave`

This demonstrates successful integration with the for Total Value Locked (TVL) data.

Request: `GET http://127.0.0.1:8000/tvl/aave`

Response (`200 OK`):

{
  "protocol": "Aave",
  "tvl_usd": 7654321000.00,
  "description": "Total Value Locked (TVL) for Aave protocol."
}

2.Endpoint: /prices/btc/latest
This demonstrates successful fetching of the latest price, which is served from the in-memory cache after the first request.

Request: GET http://127.0.0.1:8000/prices/btc/latest

Response (200 OK)

JSON {
  "symbol": "BTC",
  "price_usd": 68543.21,
  "timestamp": 1759321447,
  "source": "CoinGecko"
}

Endpoint: /health
This confirms the API is live and operational.

Request: GET http://127.0.0.1:8000/health

Response (200 OK):

JSON

{
  "status": "ok",
  "service": "Crypto Dashboard API"
}
