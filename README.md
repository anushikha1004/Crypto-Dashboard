# Real-Time Crypto Dashboard API

This project delivers a high-performance, real-time cryptocurrency dashboard and API built on FastAPI and Asyncio. It features WebSocket streaming, in-memory caching, SQL persistence for historical data, and an interactive frontend dashboard utilizing Chart.js.


# Setup and Installation
This application is designed to run in a Dockerized environment.

# Prerequisites
Python 3.10+
Docker and Docker Compose installed.


# Create and activate a virtual environment:**
    python -m venv venv
    source venv/bin/activate  # On Windows, use: .\venv\Scripts\activate
    

# Install dependencies:
    pip install -r requirements.txt

# Run the application
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Access the Dashboard:
Open your browser to: http://localhost:8000/

