#!/bin/bash
cd "$(dirname "$0")"

echo "============================================"
echo "  📜 论文写作助手 · Thesis Writing Assistant  Starting..."
echo "  http://localhost:8790"
cd ~/projects/thesis-writing-assistant

# Install deps if needed
python3 -c "import fastapi" 2>/dev/null || pip install -r requirements.txt -q

# Start server
exec python3 server.py
