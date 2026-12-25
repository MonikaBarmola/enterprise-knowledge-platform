#!/bin/bash
python rag.py
python -c "from auth import setup_database; setup_database(create_demo_users=True)"

# API runs inside the same service on a private port; only Streamlit is public
uvicorn backend.api:app --host 127.0.0.1 --port 8000 &
streamlit run frontend/app.py --server.port $PORT --server.address 0.0.0.0