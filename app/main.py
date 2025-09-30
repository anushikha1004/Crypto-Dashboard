# app/main.py

from fastapi import FastAPI, Request, HTTPException, WebSocketDisconnect,WebSocket
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.services.crypto_api import fetch_tvl, fetch_latest_price, fetch_historical_prices, COIN_ID_MAP
from app.services.exceptions import APIFetchError
from typing import Dict, List,Any
from app.db import initialize_db 
from fastapi.middleware.cors import CORSMiddleware 
from fastapi.responses import HTMLResponse
import asyncio
import json

initialize_db()

app = FastAPI(
    title="Crypto Dashboard API",
    description="REST API for fetching crypto prices and DeFi TVL data.",
    version="1.0.0"
)

origins = [
    "http://127.0.0.1:8000", 
    "http://localhost:8000",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True, 
    allow_methods=["*"], 
    allow_headers=["*"], 
)
# Setup templates directory for web interface
templates = Jinja2Templates(directory="app/templates")

#health endpoint
@app.get("/health", tags=["Monitoring"])
async def health_check():
    return {"status": "ok", "service": "Crypto Dashboard API"}


#TVL endpoint
@app.get("/tvl/{protocol_name}", response_model=Dict[str, Any], tags=["DeFi TVL"])
async def get_tvl(protocol_name: str):
    try:
        tvl_data = await fetch_tvl(protocol_name)
        return tvl_data
    except APIFetchError as e:
        raise HTTPException(status_code=503, detail=f"External API error for {protocol_name}: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")


#Price endpoints
@app.get("/prices/{symbol}/latest", response_model=Dict[str, Any], tags=["Price Data"])
async def get_latest_price(symbol: str):
    try:
        price_data = await fetch_latest_price(symbol)
        return price_data
    except APIFetchError as e:
        raise HTTPException(status_code=404, detail=f"Price data for symbol '{symbol}' not found. Detail: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")


@app.get("/prices/{symbol}", response_model=List[Dict[str, Any]], tags=["Price Data"])
async def get_historical_prices(symbol: str):
    try:
        historical_data = await fetch_historical_prices(symbol)
        return historical_data
    except APIFetchError as e:
        raise HTTPException(status_code=404, detail=f"Historical price data for symbol '{symbol}' not found. Detail: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")
    
#websocket
@app.websocket("/ws/prices")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    symbols_to_track = list(COIN_ID_MAP.keys()) + ["CUSD"] 
    
    try:
        while True:
            all_latest_prices = {}
            
            # Fetch the latest price for each symbol asynchronously
            fetch_tasks = [fetch_latest_price(symbol) for symbol in symbols_to_track]
            results = await asyncio.gather(*fetch_tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, dict):
                    all_latest_prices[result['symbol']] = result
                elif isinstance(result, Exception):
                    symbol_failed = symbols_to_track[results.index(result)]
                    print(f"Warning: Failed to fetch latest price for {symbol_failed}: {result}")
                    all_latest_prices[symbol_failed] = {"price_usd": "N/A", "error": str(result)}

            await websocket.send_json(all_latest_prices)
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

#Setup Web Interface
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def dashboard_view(request: Request):
    return templates.TemplateResponse(
        "index.html", 
        {
            "request": request, 
            "title": "Crypto Dashboard",
            "ws_url": "ws://127.0.0.1:8000/ws/prices" 
        }
    )