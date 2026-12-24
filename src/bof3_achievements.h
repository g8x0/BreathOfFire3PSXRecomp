/* RetroAchievements, Casual mode only: this port has save states and rewind, so it can never offer Hardcore. */
#pragma once
#include "bof3_guide.h"

void bof3_achievements_step();                           /* every step of the game */
void bof3_achievements_idle();                           /* while the menu is open */
void bof3_achievements_close();
void bof3_achievements_sign_in(const std::string &user, std::string password);   /* the answer shows in the rows */
void bof3_achievements_sign_out();
bool bof3_achievements_signed_in();
std::vector<Bof3GuideRow> bof3_achievement_rows(int list);   /* 0: who and how many, 1: all of them */
