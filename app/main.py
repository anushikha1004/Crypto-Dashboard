# app/main.py

from fastapi import FastAPI, Request, HTTPException, WebSocketDisconnect, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.services.crypto_api import fetch_tvl, fetch_latest_price, fetch_historical_prices, COIN_ID_MAP
from app.services.exceptions import APIFetchError
from typing import Dict, List, Any
from app.db import initialize_db 
from fastapi.middleware.cors import CORSMiddleware 
import asyncio
import json

initialize_db()
app = FastAPI(
    title="Crypto Dashboard Real-Time API",
    description=(
        "A high-performance asynchronous API for fetching real-time cryptocurrency prices, "
        "historical data, and DeFi protocol Total Value Locked (TVL). "
        "The core functionality includes a WebSocket stream and robust in-memory caching."
    ),
    version="1.0.0",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True, 
    allow_methods=["*"], 
    allow_headers=["*"], 
)
templates = Jinja2Templates(directory="app/templates")



#helath endpoint
@app.get("/health", tags=["Monitoring"], summary="Health Check")
async def health_check():
    """Checks the health of the FastAPI application."""
    return {"status": "ok", "service": "Crypto Dashboard API"}

#tvl endpoint
@app.get("/tvl/{protocol_name}", response_model=Dict[str, Any], tags=["DeFi TVL"], summary="Fetch Total Value Locked (TVL)")
async def get_tvl(protocol_name: str):
    try:
        tvl_data = await fetch_tvl(protocol_name)
        return tvl_data
    except APIFetchError as e:
        raise HTTPException(status_code=503, detail=f"External API error for {protocol_name}: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
    
# latest price endpoint
@app.get("/prices/{symbol}/latest", response_model=Dict[str, Any], tags=["Price Data"], summary="Fetch Latest Price")
async def get_latest_price(symbol: str):
    try:
        price_data = await fetch_latest_price(symbol)
        return price_data
    except APIFetchError as e:
        raise HTTPException(status_code=404, detail=f"Price data for symbol '{symbol}' not found. Detail: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
    
#price endpoint
@app.get("/prices/{symbol}", response_model=List[Dict[str, Any]], tags=["Price Data"], summary="Fetch Historical Prices")
async def get_historical_prices_route(symbol: str, start_date: str = None, end_date: str = None):
    try:
        historical_data = await fetch_historical_prices(symbol, start_date=start_date, end_date=end_date)
        return historical_data
    except APIFetchError as e:
        raise HTTPException(status_code=404, detail=f"Historical price data for symbol '{symbol}' not found. Detail: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
    
#websocket endpoint
@app.websocket("/ws/prices")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    symbols_to_track = list(COIN_ID_MAP.keys()) + ["CUSD"] 
    try:
        while True:
            fetch_tasks = [fetch_latest_price(symbol) for symbol in symbols_to_track]
            results = await asyncio.gather(*fetch_tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, dict) and 'symbol' in result:
                    await websocket.send_json(result)
                elif isinstance(result, Exception):
                    print(f"Warning: Failed to fetch a price: {result}")
            print("INFO: Streaming price update sent.") 
            await asyncio.sleep(5)
            
    except WebSocketDisconnect:
        print(f"WebSocket client disconnected.")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        try:
            await websocket.close()
        except RuntimeError:
            pass

# web interface endpoint
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def dashboard_view(request: Request):
    return templates.TemplateResponse(
        "index.html", 
        {
            "request": request, 
            "title": "Crypto Dashboard",
         }
    )