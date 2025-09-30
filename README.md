## Crypto Dashboard API

A high-performance real-time dashboard and REST API built with FastAPI, Starlette, and an in-memory caching system.

This project fetches and displays real-time cryptocurrency prices (BTC, ETH, cUSD) and DeFi Total Value Locked (TVL) data, featuring a real-time price feed via WebSockets.

## Features

* Real-Time Prices: WebSocket endpoint `/ws/prices` provides price updates every 5 seconds.
* API Endpoints: REST endpoints for latest prices, historical data, and DeFi TVL lookup.
* Caching: In-memory caching respects external API rate limits (e.g., CoinGecko).
* Database: SQLite persistence for historical price data.
* Dashboard: Simple, responsive frontend using Jinja2 templates.

## Project Setup

### Prerequisites

* Python 3.10+
* `pip` and `venv` (or equivalent environment manager like Poetry/Conda)

### 1. Clone the Repository 
git clone <your-repo-url> crypto-dashboard

cd crypt-dashboard