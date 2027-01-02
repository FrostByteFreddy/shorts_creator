#!/bin/bash
# ./setup.sh         asks what you want to make and which engine, checks everything, asks before each install
# ./setup.sh check   only looks, changes nothing
# ./setup.sh voice   only the voice and caption tools
# ./setup.sh myvoice only the container that speaks with your own voice
cd "$(dirname "$0")" || exit 1; . ./env.sh; MAC=""; [ "$(uname)" = Darwin ] && MAC=1; MODE=${1:-all}; BAD=0
case $MODE in all|check|voice|myvoice) ;; *) sed -n 2,5p setup.sh; exit 1;; esac
ok() { printf '  \033[32mOK\033[0m       %s\n' "$*"; }; no() { printf '  \033[31mMISSING\033[0m  %s\n' "$*"; BAD=1; }; opt() { printf '  \033[33moptional\033[0m %s\n' "$*"; }
ask() { [ $MODE = check ] && return 1; read -rp "  $1 [y/N] " a </dev/tty; [[ $a = [yYjJ]* ]]; }
has() { command -v "$1" >/dev/null 2>&1; }
pkg() { if [ -n "$MAC" ]; then brew install "$@"; elif has pacman; then sudo pacman -S --needed "$@"; elif has apt-get; then sudo apt-get update && sudo apt-get install "$@"; elif has dnf; then sudo dnf install "$@"; else echo "  no known package manager, please install: $*"; return 1; fi; }
captions_ok() { has ffmpeg && ffmpeg -hide_banner -filters 2>/dev/null | grep -q ' subtitles '; }
py_ok() { python3 -c 'import sys, ensurepip, venv; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; }
voice() {
  echo; echo "Voice and captions (needed for explainer videos)"; K=tools/kokoro
  HF=https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main
  if [ -x tools/voice/bin/python ] && [ -s $K/onnx/model.onnx ] && [ -s $K/voices/am_michael.bin ]; then ok "voice"
  elif ask "Install the voice? Kokoro: Python packages plus a 326 MB model from huggingface.co (free, runs on your PC)"; then
    python3 -m venv tools/voice && tools/voice/bin/pip install -q kokoro-onnx==0.7.0 soundfile numpy || { no "voice packages"; return; }
    mkdir -p $K/onnx $K/voices; [ -s $K/onnx/model.onnx ] || { curl -fL --progress-bar -o $K/model.part $HF/onnx/model.onnx && mv $K/model.part $K/onnx/model.onnx; }
    for v in am_michael; do [ -s $K/voices/$v.bin ] || { curl -fsSL -o $K/v.part $HF/voices/$v.bin && mv $K/v.part $K/voices/$v.bin; }; done
    [ -s $K/onnx/model.onnx ] && [ -s $K/voices/am_michael.bin ] && ok "voice" || no "voice download failed, run ./setup.sh voice again"
  else no "voice: ./setup.sh voice"; fi
  if [ -x tools/whisper/bin/python ]; then ok "captions"
  elif ask "Install the captions tool? Whisper: several GB of Python packages, plus about 500 MB on first use"; then
    python3 -m venv tools/whisper && tools/whisper/bin/pip install -q openai-whisper pillow && ok "captions" || no "captions"
  else no "captions: ./setup.sh voice"; fi; }
myvoice() {
  echo; echo "Your own voice (optional, needs Docker and an NVIDIA graphics card with at least 8 GB, better 12 GB)"
  if [ -n "$MAC" ]; then opt "own voice: not for the Mac yet, its parts exist only for PCs with an NVIDIA card"
  elif ! has docker; then opt "own voice: Docker is not installed"
  elif ! E=$(docker info 2>&1 >/dev/null); then case $E in *"permission denied"*) opt "own voice: you have no right to use Docker, your user must be in the group docker";; *) opt "own voice: Docker is not running";; esac
  elif docker image inspect studio-voice:1 >/dev/null 2>&1; then ok "own voice"
  else
    docker info 2>/dev/null | grep -q 'nvidia.com/gpu' || echo "  Docker does not see an NVIDIA card. Without it the voice will not work or be very slow. Install nvidia-container-toolkit, then: sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml"
    if ask "Build it? Downloads about 8 GB: PyTorch image (3.3 GB, docker.io), voice model Qwen3-TTS (4.5 GB, huggingface.co, Apache 2.0), Python packages (0.2 GB, pypi.org). Needs about 20 GB on the disk"; then
      docker build -t studio-voice:1 voice && ok "own voice. Now: ./studio, menu Edit, My Voice" || no "own voice"
    else opt "own voice: ./setup.sh myvoice"; fi; fi; }
[ $MODE = voice ] && { voice; exit $BAD; }; [ $MODE = myvoice ] && { myvoice; exit $BAD; }
# ---- questions first, answers go to config.env
[ -f config.env ] && . ./config.env
save() { printf '# written by ./setup.sh, change it any time\n# what you want to make, Claude reads this\nVIDEO_TYPE=%q\n# blender, unreal or three\nENGINE=%q\n# only for unreal: folder that contains Engine/\nUNREAL_ROOT=%q\n' "$VIDEO_TYPE" "$ENGINE" "$UNREAL_ROOT" >config.env; }
if [ $MODE = all ]; then
  echo "What kind of videos do you want to create?"
  echo "  1) Car reels          a car in a realistic scene, cut to a song"; echo "  2) Explainer videos   how a machine works, with voice and captions"; echo "  3) Product shots      one object, clean studio, slow camera"; echo "  4) Building tours     a flythrough of a house or room"; echo "  5) Type your own"
  while :; do read -rp "  Number, or several like 1 2 ${VIDEO_TYPE:+[keep: $VIDEO_TYPE]}: " a </dev/tty || exit 1; [ -z "$a" ] && [ -n "$VIDEO_TYPE" ] && break; N=""
    for x in ${a//,/ }; do case $x in 1) t="car reels";; 2) t="explainer videos";; 3) t="product shots";; 4) t="building tours";; 5) read -rp "  Describe it in your own words: " t </dev/tty;; *) N=""; t=""; echo "  Please type numbers from 1 to 5."; break;; esac; [ -n "$t" ] && N="${N:+$N, }$t"; done; [ -n "$N" ] && { VIDEO_TYPE=$N; break; }; done
  echo; echo "Which engine should render them?"
  echo "  1) Blender   best picture, recommended$([[ $VIDEO_TYPE = *car* ]] && echo ', above all for cars')"; echo "  2) Unreal    much faster, loses some effects, needs Unreal Engine 5.8"; echo "  3) three.js  flat, drawn explainers and films, very quick, not for cars"
  d=1; [ "$ENGINE" = unreal ] && d=2; [ "$ENGINE" = three ] && d=3; read -rp "  Number [$d]: " a </dev/tty; case ${a:-$d} in 2) ENGINE=unreal;; 3) ENGINE=three;; *) ENGINE=blender;; esac
  if [ $ENGINE = unreal ]; then [ -z "$UNREAL_ROOT" ] && [ -n "$UE_GUESS" ] && [ -x "$UE_GUESS/$UE_BIN" ] && UNREAL_ROOT=$UE_GUESS; while [ ! -x "$UNREAL_ROOT/$UE_BIN" ]; do read -rp "  Folder of Unreal Engine (the one that contains Engine/), empty = use Blender: " UNREAL_ROOT </dev/tty; UNREAL_ROOT=${UNREAL_ROOT/#\~/$HOME}; [ -z "$UNREAL_ROOT" ] && { ENGINE=blender; break; }; done; fi
  save; echo; echo "Saved in config.env. Now the tools."; echo
fi
echo "1. Basic tools"
if [ -n "$MAC" ]; then has brew && ok homebrew || { no 'homebrew: install it from https://brew.sh, then run ./setup.sh again'; [ $MODE = check ] || exit 1; }; fi
for x in git curl; do has $x && ok $x || { ask "Install $x?" && pkg $x; has $x && ok $x || no $x; }; done
F=ffmpeg; [ -n "$MAC" ] && F=ffmpeg-full; captions_ok || { ask "Install $F?" && pkg $F; . ./env.sh; }; captions_ok && ok "ffmpeg with captions" || no "$F (the version here cannot write captions)"
Y=python3; [ -n "$MAC" ] && Y=python; has apt-get && Y="python3 python3-venv"; py_ok || { ask "Install Python?" && pkg $Y; hash -r; }; py_ok && ok "python $(python3 -c 'import platform; print(platform.python_version())')" || no "python 3.10 or newer"
np() { python3 -c 'import numpy, PIL' 2>/dev/null; }; np || { ask "Install numpy and pillow? Small, only inside this folder" && python3 -m venv tools/base && tools/base/bin/pip install -q numpy pillow; . ./env.sh; hash -r; }; np && ok "numpy, pillow" || no "numpy and pillow"
echo; echo "2. Blender (always needed, Unreal gets its scenes from it)"
if has blender; then v=$(blender --version 2>/dev/null | sed -n 's/^Blender \([0-9.]*\).*/\1/p' | head -1); [ "${v%%.*}" -ge 5 ] 2>/dev/null && ok "blender $v (made with 5.3.1)" || no "blender $v is too old, get 5.3 or newer from https://www.blender.org/download/"
elif [ -n "$MAC" ]; then ask "Install Blender? With Homebrew" && brew install --cask blender; has blender && ok blender || no "blender: brew install --cask blender"
else no "blender: get it from https://www.blender.org/download/, unpack it, then: ln -s /path/to/blender ~/.local/bin/blender"; fi
three() {                                                                 # the version is fixed, so pictures stay the same everywhere
  V=0.188.0; SUM=GaivmqgAanchd5Jcw3qV2BY6HwWjkJsYDIuG7MHFNAiVFqrJJjgUtZR+wfCNNIfoWb7pFGcI5nywzfeyvCamYg==; D=$(mktemp -d) || return 1
  curl -fL --progress-bar -o "$D/three.tgz" https://registry.npmjs.org/three/-/three-$V.tgz && [ "$(openssl dgst -sha512 -binary "$D/three.tgz" | openssl base64 -A)" = "$SUM" ] && tar xzf "$D/three.tgz" -C "$D" &&
    rm -rf tools/three && mkdir -p tools/three/examples && mv "$D/package/LICENSE" "$D/package/package.json" "$D/package/build" tools/three/ && mv "$D/package/examples/jsm" tools/three/examples/; rm -rf "$D"; [ -s tools/three/build/three.module.js ]; }
browser() { for b in google-chrome-stable google-chrome chromium chromium-browser brave brave-browser microsoft-edge "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "/Applications/Chromium.app/Contents/MacOS/Chromium" "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"; do has "$b" && return 0; done; return 1; }
echo; echo "   three.js (optional: draws simple scenes very quickly)"
if [ -s tools/three/build/three.module.js ]; then ok "three.js"; elif ask "Install three.js? From npmjs.org, 4 MB, MIT licence, only inside this folder" && three; then ok "three.js"; else opt "three.js: ./setup.sh"; fi
browser && ok "a browser that can draw (Chrome, Chromium, Brave or Edge)" || opt "Chrome, Chromium, Brave or Edge: three.js needs one of them to draw"
echo; echo "3. Claude Code (this runs everything)"
has claude && ok "claude $(claude --version 2>/dev/null)" || { ask "Install Claude Code? Official installer from claude.ai" && curl -fsSL https://claude.ai/install.sh | bash; has claude && ok claude || no "claude: curl -fsSL https://claude.ai/install.sh | bash"; }
echo; echo "4. Helpers (optional: second opinions and reference pictures)"
has agy && ok "agy $(agy --version 2>/dev/null)" || { ask "Install agy? Google Antigravity, installer from antigravity.google" && curl -fsSL https://antigravity.google/cli/install.sh | bash; has agy && ok agy || opt "agy: curl -fsSL https://antigravity.google/cli/install.sh | bash"; }
has codex && ok "$(codex --version 2>/dev/null | tail -1)" || { ask "Install codex? OpenAI Codex, installer from chatgpt.com" && curl -fsSL https://chatgpt.com/codex/install.sh | sh; has codex && ok codex || opt "codex: curl -fsSL https://chatgpt.com/codex/install.sh | sh"; }
case "$VIDEO_TYPE" in "car reels"|"product shots"|"building tours") echo; echo "Voice and captions: not needed for $VIDEO_TYPE. If you want them later: ./setup.sh voice";; *) voice;; esac
echo; echo "5. Your choice"; ok "videos: ${VIDEO_TYPE:-not chosen yet}"; ok "engine: ${ENGINE:-blender}"; [ "$ENGINE" = unreal ] && { [ -x "$UNREAL_ROOT/$UE_BIN" ] && ok "Unreal found" || no "Unreal not found in '$UNREAL_ROOT', change config.env"; }
echo; if [ $BAD = 0 ]; then echo "All set. Log in once to each tool (claude, agy, codex), then type:  claude"; else echo "Something is still missing, see above. Run ./setup.sh again afterwards."; fi; exit $BAD
