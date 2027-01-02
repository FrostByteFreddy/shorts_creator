# sourced by all shell scripts here: finds the tools on Mac and Linux
_R=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)
if [ "$(uname)" = Darwin ]; then
  for _d in /usr/local/bin /opt/homebrew/bin /usr/local/opt/ffmpeg-full/bin /opt/homebrew/opt/ffmpeg-full/bin; do [ -d "$_d" ] && PATH="$_d:$PATH"; done
  [ -d /Applications/Blender.app/Contents/MacOS ] && PATH="$PATH:/Applications/Blender.app/Contents/MacOS"                      # Blender from blender.org instead of Homebrew
  UE_BIN=Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor; UE_CMD=Engine/Binaries/Mac/UnrealEditor-Cmd; UE_GUESS="/Users/Shared/Epic Games/UE_5.8"
else UE_BIN=Engine/Binaries/Linux/UnrealEditor; UE_CMD=Engine/Binaries/Linux/UnrealEditor-Cmd; UE_GUESS=""; fi
PATH="$HOME/.local/bin:$PATH"; [ -d "$_R/tools/base/bin" ] && PATH="$_R/tools/base/bin:$PATH"; export PATH
