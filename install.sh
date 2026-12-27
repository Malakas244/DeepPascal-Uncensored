#!/bin/bash
# DeepPascal-Uncensored - One-Click Installer
# Created by Konstantinos Konstantinou - Limassol, Cyprus
set -e

echo "🚀 DeepPascal-Uncensored Installer"
echo "================================"
echo ""

# Check requirements
command -v git >/dev/null 2>&1 || { echo "❌ git is required. Install it first."; exit 1; }
command -v cmake >/dev/null 2>&1 || { echo "❌ cmake is required. Install it first."; exit 1; }
command -v nvcc >/dev/null 2>&1 || { echo "❌ CUDA (nvcc) is required. Install CUDA 12.x first."; exit 1; }

# Check for P100 GPUs
echo "🔍 Checking hardware..."
nvidia-smi --query-gpu=index,name,compute_cap --format=csv,noheader 2>/dev/null | while read line; do
    echo "   Found: $line"
done

echo ""
echo "📦 Building DeepPascal-Uncensored engine..."
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=60
make -j$(nproc)

echo ""
echo "✅ Build complete!"
echo ""
echo "To start the server:"
echo "  ./run.sh"
echo ""
echo "API will be at: http://YOUR_IP:8081/v1/chat/completions"
