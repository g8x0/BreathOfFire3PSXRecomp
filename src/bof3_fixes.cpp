/* Things about the game itself that a player may want put right: so far the Desert of Death.
 * Names and numbers are from bof3-decomp (area189_13.c). */
#include "bof3_options.h"
#include "func_override.h"
#include "mod_plugins.h"
#include "cpu_state.h"
#include <cmath>
#include <cstdio>
#include <string>

namespace {

constexpr uint32_t kEnterArea = 0x8019FAA0;            /* Game_EnterArea(area, x, y, facing) */
constexpr uint32_t kText = 0x8014F800;                 /* UI_TextDraw(x, y, palette, count, text) */
constexpr uint32_t kUpdateField = 0x80197378;
constexpr uint32_t kGameMode = 0x80143B90, kArea = 0x80143F00, kLeader = 0x80145E90, kDesertFlags = 0x801448D8 + 0x5B0 + 14 * 8;
constexpr uint32_t kTexts = 0x80010000;                /* the messages of the area: a table of offsets, then the text */

enum { DESERT = 189, CAMP_DAY = 191, CAMP_NIGHT = 192, CAMP_NOTE = 108 };

/* The desert is a square of 0x1000 to a side of what the walk counts in; one step is 1. Its people start at the first
 * spot, and whoever comes to x 0x16xx or 0x17xx with y under 0x1100 has crossed it. */
constexpr int kStartX = 0x1200, kStartY = 0x17FF, kNearX = 0x1700, kNearY = 0x1118, kGoalX = 0x1700, kGoalY = 0x1080;

/* The note in the tent says west twice where the guide in the first camp, the stars and the Japanese game say east. */
void desert_note() {
    const int area = psx_mod_read_half(kArea);
    if (area != CAMP_DAY && area != CAMP_NIGHT) return;
    const bool right = bof3_option_index("fixes.desert_note") == 1;
    const uint32_t text = kTexts + psx_mod_read_half(kTexts + CAMP_NOTE * 2);
    static const int places[] = {119, 139};
    for (const int place : places) {
        const uint32_t at = text + place;
        const char *from = right ? "west" : "east", *to = right ? "east" : "west";
        int i = 0;
        while (i < 4 && psx_mod_read_byte(at + i) == (uint8_t)from[i]) ++i;
        if (i == 4)
            for (i = 0; i < 4; ++i) psx_mod_write_byte(at + i, (uint8_t)to[i]);
    }
}

/* The short way: the walk begins twenty-odd steps before the end of it. */
int enter_area(CPUState *cpu) {
    if ((cpu->gpr[4] & 0xFFFF) == DESERT && cpu->gpr[5] == (uint32_t)kStartX << 16 && cpu->gpr[6] == (uint32_t)kStartY << 16 &&
        bof3_option_index("fixes.desert_walk") == 1) {
        cpu->gpr[5] = (uint32_t)kNearX << 16;
        cpu->gpr[6] = (uint32_t)kNearY << 16;
    }
    return 0;
}

const char *const kWinds[] = {"NW", "NNW", "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW"};

void say(CPUState *cpu, int x, int y, const std::string &text) {
    static uint32_t place = 0;
    if (!place) place = psx_mod_alloc_guest_memory(48, 4);
    if (!place) return;
    for (size_t i = 0; i <= text.size() && i < 48; ++i) psx_mod_write_byte(place + (uint32_t)i, i < text.size() && text[i] != ' ' ? (uint8_t)text[i] : i < text.size() ? 0xFF : 0);
    const uint32_t stack = cpu->gpr[29];
    cpu->gpr[29] = stack - 32;                         /* the fifth value goes over the stack */
    psx_mod_write_word(stack - 32 + 16, place);
    psx_mod_call_guest(cpu, kText, kUpdateField, (uint32_t)(int32_t)x, (uint32_t)y, 0, (uint32_t)text.size());
    cpu->gpr[29] = stack;
}

}  // namespace

void bof3_fixes_step() { desert_note(); }

/* Every picture of the map, before the game draws it. */
void bof3_fixes_field(CPUState *cpu) {
    if (psx_mod_read_half(kArea) != DESERT || psx_mod_read_byte(kGameMode) != 2) return;
    const int compass = bof3_option_index("fixes.desert_compass");
    if (compass <= 0) return;
    std::string text = std::string("Facing ") + kWinds[psx_mod_read_byte(kLeader + 8) & 15];
    if (compass == 2) {
        const double x = psx_mod_read_half(kLeader + 0x36), y = psx_mod_read_half(kLeader + 0x3A);
        const double angle = std::atan2(kGoalX - x, y - kGoalY);                    /* 0 is north, east is more */
        text += std::string("  Oasis ") + kWinds[(int)std::lround(angle / 3.14159265358979 * 8 + 2 + 16) & 15];
    }
    say(cpu, 160 - (int)text.size() * 4, 222, text);
}

namespace {
struct Register {
    Register() { func_override_add("bof3.fixes.desert.walk", kEnterArea, enter_area, FO_CREDIT_SELF); }
} s_register;
}  // namespace
