#!/usr/bin/env bash
# Starts a finished Linux release without a disc: check_start.sh <folder with the .AppImage and the .zip> <version> <pictures folder>
# .github/workflows/linux.yml runs it on several distributions. It cannot play the game: the disc is the player's own and is
# never uploaded. It checks what a new system usually breaks: libraries, the launcher's window, the AppImage, SDL.
set -uo pipefail
in="$(cd "$1" && pwd)"; version="$2"; mkdir -p "$3"; out="$(cd "$3" && pwd)"
work="$(mktemp -d)"; fails=0
ok() { echo "ok    $*"; }
bad() { echo "FAIL  $*"; fails=$((fails + 1)); }
image="$in/BreathOfFire3-$version-Linux-x64.AppImage"; zip="$in/breathoffire3-$version-linux-x64.zip"
. /etc/os-release; echo "== $PRETTY_NAME, $(ldd --version 2>&1 | head -1)"

for f in "$image" "$zip"; do ( cd "$in" && sha256sum -c "$(basename "$f").sha256" >/dev/null ) && ok "checksum of $(basename "$f")" || bad "checksum of $(basename "$f")"; done
unset APPIMAGE APPDIR
export HOME="$work/home" SDL_AUDIODRIVER=dummy; mkdir -p "$HOME"
unset XDG_DATA_HOME

# As RecompLauncher uses it: unpacked, from a plain folder, APPIMAGE not set.
cp "$image" "$work/game.AppImage"; chmod +x "$work/game.AppImage"
( cd "$work" && ./game.AppImage --appimage-extract >/dev/null ) && ok "the AppImage unpacks" || bad "the AppImage does not unpack"
root="$work/squashfs-root"; [ -d "$root" ] || root="$work/AppDir"
said="$(cd / && "$root/AppRun" --version)"
[ "$said" = "Breath of Fire III Recomp $version" ] && ok "RecompLauncher's way: the game says '$said'" || bad "the game says '$said'"
said="$(cd / && "$work/game.AppImage" --appimage-extract-and-run --version)"
[ "$said" = "Breath of Fire III Recomp $version" ] && ok "--appimage-extract-and-run starts the game" || bad "--appimage-extract-and-run says '$said'"

mkdir "$work/My Games"; ( cd "$work/My Games" && unzip -q "$zip" ); folder="$work/My Games/breathoffire3-$version-linux-x64"
[ -x "$folder/BreathOfFire3PSXRecomp" ] && [ -x "$folder/Breath of Fire III Companion" ] && ok "the zip's programs can be started" || bad "the zip's programs are not executable"
for f in BreathOfFire3PSXRecomp libSDL3.so.0; do
  missing="$(ldd "$folder/$f" | grep 'not found')"; [ -z "$missing" ] && ok "$f finds its libraries" || bad "$f: $missing"
done

# The free BIOS alone, without a disc: the recompiled code, the renderer and the files in the player's folder.
boot() {   # name, program, more arguments
  local name="$1"; shift
  LIBGL_ALWAYS_SOFTWARE=1 "$@" --bios-only --hidden-window --data-dir "$work/$name" > "$work/$name.log" 2>&1 & local pid=$!
  sleep 25
  if kill -0 $pid 2>/dev/null; then ok "the game runs without a disc ($name)"; else wait $pid; bad "the game stops: exit $? ($name)"; tail -40 "$work/$name.log" | sed 's/^/      /'; fi
  grep -i 'opengl\|renderer' "$work/$name.log" | head -3 | sed 's/^/      /'
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
  [ -f "$work/$name/settings.toml" ] && ok "settings are in the folder asked for ($name)" || bad "no settings.toml in the folder asked for ($name)"
}
boot opengl "$folder/BreathOfFire3PSXRecomp"
boot appimage "$root/AppRun"

# SDL as the game has it: a window with OpenGL, sound and controllers.
if command -v python3 >/dev/null; then
  LIBGL_ALWAYS_SOFTWARE=1 python3 - "$folder/libSDL3.so.0" <<'PY' && ok "SDL opens a window with OpenGL" || bad "SDL opens no OpenGL window"
import ctypes, sys
sdl = ctypes.CDLL(sys.argv[1])
for name in ("SDL_GetError", "SDL_GetCurrentVideoDriver"): getattr(sdl, name).restype = ctypes.c_char_p
sdl.SDL_CreateWindow.restype = sdl.SDL_GL_CreateContext.restype = sdl.SDL_GL_GetProcAddress.restype = ctypes.c_void_p
sdl.SDL_CreateWindow.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint64]
sdl.SDL_GL_CreateContext.argtypes = [ctypes.c_void_p]
sdl.SDL_Init.restype = ctypes.c_bool
def need(value):
    if not value: sys.exit("      SDL: " + sdl.SDL_GetError().decode())
    return value
need(sdl.SDL_Init(0x10 | 0x20 | 0x2000))
window = need(sdl.SDL_CreateWindow(b"test", 640, 480, 2))
need(sdl.SDL_GL_CreateContext(window))
get = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_uint)(need(sdl.SDL_GL_GetProcAddress(b"glGetString")))
print("     ", sdl.SDL_GetCurrentVideoDriver().decode(), "-", get(0x1F02).decode())
PY
fi

# The launcher: its window opens and stays, from the zip and from the AppImage's own first start.
show() {   # name, program
  LIBGL_ALWAYS_SOFTWARE=1 "$2" > "$work/$1.log" 2>&1 & local pid=$!
  for _ in $(seq 40); do sleep 1; ids="$(xdotool search --onlyvisible --name 'Breath of Fire' 2>/dev/null)"; [ -n "$ids" ] && break; kill -0 $pid 2>/dev/null || break; done
  sleep 6
  import -window root "$out/$ID-$1.png" 2>/dev/null || magick import -window root "$out/$ID-$1.png"
  if kill -0 $pid 2>/dev/null && [ -n "$ids" ]; then ok "the launcher opens ($1)"; else bad "the launcher does not open ($1)"; sed 's/^/      /' "$work/$1.log" | head -40; fi
  pkill -P $pid 2>/dev/null; kill $pid 2>/dev/null; wait $pid 2>/dev/null; pkill -f 'Breath of Fire III Companion' 2>/dev/null; sleep 1
}
show zip "$folder/Breath of Fire III Companion"
APPIMAGE="$work/game.AppImage" show image "$root/AppRun"
home="$HOME/.local/share/breath-of-fire-3-recomp"
[ "$(cat "$home/VERSION" 2>/dev/null)" = "$version" ] && [ -x "$home/BreathOfFire3PSXRecomp" ] && ok "the AppImage put the game in the player's data folder" || bad "no game in $home"
echo "== $fails failed"; [ $fails = 0 ]
