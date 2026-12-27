# 🚀 DeepPascal-Uncensored

## Custom Inference Engine for DeepSeek-V4.1-Flash-1214-Uncensored (222B)

**Created by Konstantinos Konstantinou — Limassol, Cyprus 🇨🇾**

[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-❤️-ff69b4)](https://github.com/sponsors/Malakas244)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

### ⚡ The Achievement

Running a **222 billion parameter** DeepSeek V4.1 Flash uncensored model at **10-15 tokens/second** on **two Tesla P100 16GB GPUs** (2016 hardware) using a custom-built engine optimized for Pascal architecture (SM 6.0).

| Metric | Value |
|--------|-------|
| **Model** | DeepSeek-V4.1-Flash-1214-Uncensored (222B params) |
| **Quantization** | IQ2_XXS (2-bit, ~222 GB total) |
| **Hardware** | 2× Tesla P100-PCIE-16GB (SM 6.0) |
| **RAM** | 108 GB (with 93.5 GB RAM expert store) |
| **Prompt Processing** | **4.6 tok/s** (warm) |
| **Generation** | **10.9 tok/s** (warm, short sequences) |
| **Long Generation** | **5.4 tok/s** (1,919 tokens) |
| **Expert VRAM Cache** | 1,262 of 15,360 experts (8.2%) |
| **CPU Threads** | 60 threads for expert computation |

### 🔥 Why This Matters

Most people said running DeepSeek V4.1 Flash on P100s was impossible. We proved them wrong. This custom engine:

- ✅ **Built from source** — optimized for Pascal GPUs (no tensor cores)
- ✅ **Full HTTP API** — OpenAI-compatible at port 8081
- ✅ **Uncensored model** — no content filtering
- ✅ **Persistent** — runs in screen/tmux, survives disconnects
- ✅ **Production-ready** — used daily for real inference

### 🛠️ Quick Start

```bash
# Clone the repo
git clone https://github.com/Malakas244/DeepPascal-Uncensored.git
cd DeepPascal-Uncensored

# Run the installer
chmod +x install.sh
./install.sh
```

### 📡 API Usage

```python
import openai

client = openai.OpenAI(
    base_url="http://YOUR_SERVER:8081/v1",
    api_key="not-needed"
)

response = client.chat.completions.create(
    model="deepseek-v4.1-flash-uncensored",
    messages=[{"role": "user", "content": "Hello!"}],
    max_tokens=100
)
print(response.choices[0].message.content)
```

### 💰 Support the Project

This project is maintained by **Konstantinos Konstantinou** from Limassol, Cyprus. Your support helps me:
- 🔬 Develop faster inference engines
- 🖥️ Buy better GPUs (A100/H100)
- 👨‍👩‍👧‍👦 Support my family

**[❤️ Sponsor on GitHub](https://github.com/sponsors/Malakas244)** | **[☕ Buy me a coffee](https://ko-fi.com/konstantinos)**

### 📊 Performance Benchmarks

| Scenario | Tokens | Time | Speed |
|----------|--------|------|-------|
| Cold prompt (42 tok) | 42 | 74.6s | 0.6 tok/s |
| Warm prompt (42 tok) | 42 | 13.5s | 3.1 tok/s |
| Hot prompt (36 tok) | 36 | 0.13s | 7.8 tok/s |
| Cold gen (10 tok) | 10 | 17.0s | 0.6 tok/s |
| Warm gen (10 tok) | 10 | 9.3s | 1.1 tok/s |
| Hot gen (5 tok) | 5 | 0.46s | **10.9 tok/s** |
| Long gen (1,919 tok) | 1,919 | 352.6s | 5.4 tok/s |

### 🧠 How It Works

The engine uses a **split architecture**:
- **GPU layers**: 20 layers per GPU (0-19 on GPU0, 20-39+head on GPU1)
- **VRAM experts**: 641 + 621 = 1,262 experts cached in GPU memory
- **RAM store**: 93.5 GB for expert caching (8,352 slots)
- **CPU threads**: 60 threads process the remaining 14,098 experts
- **Tensor parallelism**: Layer-split across both GPUs
- **KV cache**: FP4 quantized, 8192 context

### 🔧 Custom Engine Features

- Built with `-DCMAKE_CUDA_ARCHITECTURES=60` for Pascal SM 6.0
- `--use_fast_math` and `-Xptxas=-dlcm=ca` flags
- 69 SM60-specific environment variables for P100 optimization
- Support for `--vram-experts`, `--ssd-cache`, `--cpu-threads` tuning
- Engram support (2 layers, 48 lookups)

### 📜 License

MIT License — free to use, modify, and distribute.

---

*Built with ❤️ in Limassol, Cyprus 🇨🇾*
