/* The Masters page of the settings menu: study with a master you have met without walking back to them. */
#pragma once
#include <string>
#include <vector>

struct Bof3Pupil {
    int who = 0;                    /* the character's place in the save */
    std::string name;
    int master = -1;                /* now studying with; -1 is nobody */
};

bool bof3_masters_on();             /* the option is on */
bool bof3_masters_ready();          /* a game is running and the party is walking around */
std::vector<Bof3Pupil> bof3_pupils();
std::vector<int> bof3_masters_met();        /* those who already take pupils */
std::string bof3_master_name(int master);   /* -1: "Nobody" */
std::string bof3_master_effect(int master); /* what a level-up brings with them */
std::string bof3_master_lesson(const Bof3Pupil &pupil, bool *ready);  /* what they teach next, and when */
std::string bof3_masters_lessons();         /* one line for each master, for the spoiler file */
void bof3_master_choose(int who, int master);
bool bof3_master_learn(int who);    /* the lesson is given as soon as the game goes on */
