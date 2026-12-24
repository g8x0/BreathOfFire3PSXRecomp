/* The decoders behind music packs, built once here. FLAC is built inside bof3_music.cpp, because the toolkit has a copy of its own. */
#define DR_MP3_IMPLEMENTATION
#define DR_WAV_IMPLEMENTATION
#include "../third_party/audio/dr_mp3.h"
#include "../third_party/audio/dr_wav.h"
#include "../third_party/audio/stb_vorbis.c"
