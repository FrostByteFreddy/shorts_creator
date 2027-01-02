# The voice that sounds like you. Built by ./setup.sh myvoice, started by pipeline/own_voice.py without any network.
# Model: Qwen3-TTS 1.7B Base, Apache 2.0, https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base
FROM pytorch/pytorch:2.14.1-cuda13.0-cudnn9-runtime
RUN apt-get update && apt-get install -y --no-install-recommends sox libsndfile1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir qwen-tts==0.1.1
RUN python -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen3-TTS-12Hz-1.7B-Base', local_dir='/model')"
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HOME=/tmp NUMBA_CACHE_DIR=/tmp
COPY say.py /say.py
CMD ["python", "/say.py"]
