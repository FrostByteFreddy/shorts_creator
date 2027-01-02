# The voice that sounds like you. Built by ./setup.sh myvoice, started by pipeline/own_voice.py without any network.
# Model: Qwen3-TTS 1.7B Base, Apache 2.0, https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base
# The base image exists for amd64 only.
FROM pytorch/pytorch:2.14.1-cuda13.0-cudnn9-runtime
RUN apt-get update && apt-get install -y --no-install-recommends sox libsndfile1 && rm -rf /var/lib/apt/lists/*
# PIP_BREAK_SYSTEM_PACKAGES: torch sits in the Python of Ubuntu 24.04, which refuses pip otherwise.
# --no-deps: qwen-tts also asks for gradio, only for its demo page. The list is the rest of what it needs, torch and torchaudio are in the base image.
RUN export PIP_BREAK_SYSTEM_PACKAGES=1 PIP_NO_CACHE_DIR=1 && pip install transformers==4.57.3 accelerate==1.12.0 librosa==0.11.0 soundfile sox onnxruntime einops && pip install --no-deps qwen-tts==0.1.1
# Packages that do not fit together show up here, before the big download
RUN NUMBA_CACHE_DIR=/tmp python -c "import torch, torchaudio; from qwen_tts import Qwen3TTSModel; assert torch.version.cuda, 'torch without CUDA'"
RUN python -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen3-TTS-12Hz-1.7B-Base', revision='fd4b254389122332181a7c3db7f27e918eec64e3', local_dir='/model')" && chmod -R a+rX /model
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HOME=/tmp NUMBA_CACHE_DIR=/tmp
COPY say.py /say.py
RUN chmod 644 /say.py
CMD ["python", "/say.py"]
