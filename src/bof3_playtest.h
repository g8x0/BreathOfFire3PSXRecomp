/* The keys for marking a bug while playing (bof3_playtest.cpp). Off unless diagnostics/on.txt is in the game's folder. */
#pragma once
#include <string>

bool bof3_playtest_on();
void bof3_playtest_step();                             /* every step of the game */
bool bof3_playtest_key(int key, const char *over);     /* 'b', 'n' or ','; `over`: the page of the menu that is open, or nullptr */
/* With OpenGL ready, before anything of ours is drawn (the clip), and after it (the picture of a mark). */
void bof3_playtest_before_menu(int w, int h);
void bof3_playtest_after_menu(int w, int h);
std::string bof3_playtest_banner();                    /* "MARK 3" for a moment after a mark */
void bof3_playtest_detach();                           /* the OpenGL context goes away */
