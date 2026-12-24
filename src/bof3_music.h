/* Music packs: see bof3_music.cpp. Songs are numbered from 1. */
#pragma once
void bof3_music_step(void);
int bof3_song_count(void);
int bof3_song_now(void);            /* the one the game is playing, 0: none */
bool bof3_song_in_pack(int song);

/* The jukebox: see bof3_jukebox.cpp. */
struct CPUState;
const char *bof3_song_name(int song);
bool bof3_song_playable(int song);
bool bof3_jukebox_ready(void);
int bof3_jukebox_song(void);        /* the chosen one, 0: none */
void bof3_jukebox_play(int song);   /* 0: back to the music of the place */
void bof3_jukebox_field(CPUState *cpu);
