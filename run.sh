#!/bin/bash
# DeepPascal-Uncensored - Server Launcher
# Created by Konstantinos Konstantinou - Limassol, Cyprus
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR/build"

# Configuration - EDIT THESE
MODEL_PATH="/path/to/DeepSeek-V4.1-Flash-1214-Uncensored-HC-IQ2_XXS-00001-of-00008.gguf"
ENGRAM_PATH="/path/to/engram-iq4nl.gguf"
GPU_IDS="0,1"
PORT="${PORT:-8081}"
HOST="${HOST:-0.0.0.0}"

echo "🚀 Starting DeepPascal-Uncensored..."
echo "Model: $MODEL_PATH"
echo "Port: $PORT"

export PYTHONPATH=$(dirname "$SCRIPT_DIR")/terminal

# Start the server
python3 server.py \
    --engine strata \
    --config profile.json \
    --port "$PORT" \
    --host "$HOST"
