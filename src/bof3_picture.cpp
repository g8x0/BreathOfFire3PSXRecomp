/* The picture beyond the PlayStation's: a wide view of the maps.
 *
 * The toolkit draws the strips left and right of the old picture, and [widescreen.cull] in game.toml lets the game
 * send it the tiles and sprites out there. What is left is here: when the wide view is on (only while a map is being
 * drawn, so menus and movies keep their shape), how many columns of tiles the game goes through, and the people it
 * would leave out. Without a wide picture nothing here does anything. Names are from bof3-decomp. */
#include <cstring>

#include "bof3_options.h"
#include "func_override.h"
#include "mod_plugins.h"
#include "cpu_state.h"

namespace {

constexpr uint32_t kCameraUpdate = 0x801527E4;    /* Camera_Update: runs every frame a map is on screen */
constexpr uint32_t kDrawRing = 0x801530D0;        /* Area_CellDrawRing */
constexpr uint32_t kProjectVisible = 0x8015A9A4;  /* Actor_ProjectVisible */
constexpr uint32_t kSceneMode = 0x8014933B;       /* g_AreaSceneMode */
constexpr uint32_t kRefreshCount = 0x80149333;    /* g_AreaCameraRefreshCount: frames to still draw the tiles in */
constexpr uint32_t kFrameCount = 0x80143E6C;      /* g_FrameCount */
constexpr uint32_t kDrawOTag = 0x8017B9CC;        /* DrawOTag(list): everything of a frame goes to the screen here */
constexpr uint32_t kSelf = 0x1F800044;            /* g_Self: the actor being worked on */
constexpr uint32_t kMargins = 0x80182174;         /* g_ActorCullMargins */
constexpr uint32_t kActors = 0x8014828C, kActorCount = 0x8014832D, kMostActors = 40; /* g_AreaGridActors */

uint32_t s_seen_at;    /* the frame a map was last on screen in */
bool s_seen;

int map_on_screen(void) {
    return s_seen && psx_mod_read_word(kFrameCount) - s_seen_at <= 8;
}

/* "Picture shape", at the start and whenever the player changes it. */
void take_shape(void) {
    static unsigned seen = ~0u;
    static char now[8] = "4:3";
    if (seen == bof3_options_generation) return;
    seen = bof3_options_generation;
    const char *shape = bof3_option_get("picture.shape");
    if (!std::strcmp(shape, now)) return;
    std::strncpy(now, shape, sizeof now - 1);
    if (!std::strcmp(shape, "window")) {
        psx_mod_set_adaptive_display_aspect(32, 9);
    } else if (!std::strcmp(shape, "4:3")) {
        psx_mod_set_fixed_display_aspect(4, 3);
    } else {
        psx_mod_set_fixed_display_aspect(!std::strcmp(shape, "32:9") ? 32 : !std::strcmp(shape, "21:9") ? 21 : 16, 9);
    }
}

/* The tiles are only drawn anew while the camera moves, so a picture that has just become wider asks for it. */
int camera_update(CPUState *) {
    static int32_t shown = 0;
    psx_mod_set_world_scene_predicate(map_on_screen);
    take_shape();
    s_seen_at = psx_mod_read_word(kFrameCount);
    s_seen = true;
    const int32_t wide = psx_mod_widescreen_view_x_margin();
    if (wide != shown) {
        shown = wide;
        psx_mod_write_byte(kRefreshCount, 3);
    }
    return 0;
}

/* The game leaves out some columns of its 28 by 56 tiles at both sides, by the camera's angle and height. Scene mode
 * 0x23 is its own way to leave out none. */
int draw_ring(CPUState *cpu) {
    if (psx_mod_widescreen_view_x_margin() <= 0) return 0;
    const uint8_t mode = psx_mod_read_byte(kSceneMode);
    psx_mod_write_byte(kSceneMode, 0x23);
    func_override_call_original(cpu);
    psx_mod_write_byte(kSceneMode, mode);
    return 1;
}

/* An actor left out for being too far to the side is put back when the wide view shows that place. */
int project_visible(CPUState *cpu) {
    const int32_t wide = psx_mod_widescreen_x_margin();
    if (wide <= 0) return 0;
    func_override_call_original(cpu);
    const uint32_t self = psx_mod_read_word(kSelf);
    const uint8_t flags = psx_mod_read_byte(self);
    if (!(flags & 0x80)) return 1;
    const uint32_t row = kMargins + (psx_mod_read_byte(psx_mod_read_word(self + 0x54) + 3) >> 3 & 1) * 4;
    const int x = (int16_t)psx_mod_read_half(self + 0x2E), y = (int16_t)psx_mod_read_half(self + 0x30);
    const int right = psx_mod_read_byte(row), left = psx_mod_read_byte(row + 1);
    const int bottom = psx_mod_read_byte(row + 2), top = psx_mod_read_byte(row + 3);
    const uint8_t count = psx_mod_read_byte(kActorCount);
    if (x > 320 + right + wide || x < -left - wide || y > 240 + bottom || y < -top) return 1;
    psx_mod_write_byte(self, flags & 0x7F);
    if (count < kMostActors) {
        psx_mod_write_byte(kActorCount, count + 1);
        psx_mod_write_word(kActors + 4 * count, self);
    }
    return 1;
}

/* Skies, fades, flashes and dark bars are plain rectangles as wide as the old screen, made in many places of the game.
 * All of them pass here: those are made as wide as the picture. */
int draw_list(CPUState *cpu) {
    const int32_t wide = psx_mod_widescreen_view_x_margin();
    if (wide <= 0 || !map_on_screen()) return 0;
    auto x = [](uint32_t at) { return (int32_t)(int16_t)psx_mod_read_half(at); };
    auto set = [](uint32_t at, int32_t v) { psx_mod_write_half(at, (uint16_t)v); };
    uint32_t node = cpu->gpr[4];
    for (int i = 0; i < 20000; i++) {
        const uint32_t at = 0x80000000u | (node & 0x1FFFFC), tag = psx_mod_read_word(at);
        const uint32_t kind = (tag >> 24) ? psx_mod_read_byte(at + 7) & 0xFC : 0;
        if (kind == 0x60) {                              /* a tile: corner, then width and height */
            const int32_t left = x(at + 8), width = x(at + 12);
            if (left <= 0 && left > -wide && left + width >= 319) {
                set(at + 8, -wide);
                set(at + 12, 320 + 2 * wide);
            }
        } else if (kind == 0x28 || kind == 0x38) {       /* four corners, one colour or one each */
            const uint32_t step = kind == 0x28 ? 4 : 8;
            const uint32_t corner[4] = {at + 8, at + 8 + step, at + 8 + 2 * step, at + 8 + 3 * step};
            const int32_t a = x(corner[0]), b = x(corner[1]);
            const int32_t left = a < b ? a : b, right = a < b ? b : a;
            if (left <= 0 && left > -wide && right >= 319 && x(corner[2]) == a && x(corner[3]) == b &&
                x(corner[0] + 2) == x(corner[1] + 2) && x(corner[2] + 2) == x(corner[3] + 2)) {
                for (uint32_t c : corner) set(c, x(c) == left ? -wide : 320 + wide);
            }
        }
        if (tag & 0x800000) break;
        node = tag;
    }
    return 0;
}

struct Register {
    Register() {
        func_override_add("bof3.wide.camera", kCameraUpdate, camera_update, FO_CREDIT_SELF);
        func_override_add("bof3.wide.shapes", kDrawOTag, draw_list, FO_CREDIT_SELF);
        func_override_add("bof3.wide.tiles", kDrawRing, draw_ring, FO_CREDIT_SELF);
        func_override_add("bof3.wide.actors", kProjectVisible, project_visible, FO_CREDIT_SELF);
    }
} s_register;

}  // namespace
