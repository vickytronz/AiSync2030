#!/usr/bin/env python3.11
"""AiSync2030 web app entry point.

    python3 app.py                 # http://localhost:8000
    PORT=9000 python3 app.py       # custom port
"""
from aisync2030.app import serve

if __name__ == "__main__":
    serve()
