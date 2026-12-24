/* Picture packs. The toolkit finds and draws the new pictures; this tells it which folder to take them from. */
#include "bof3_options.h"
#include "gpu_hd_textures.h"

#include <cstdio>
#include <cstring>
#include <string>

void bof3_pictures_step(void) {
    static unsigned seen = ~0u;
    static std::string shown = "off0";
    if (seen == bof3_options_generation) return;
    seen = bof3_options_generation;
    const std::string pack = bof3_option_get("packs.pictures");
    const bool on = pack != "off", collect = !std::strcmp(bof3_option_get("packs.collect"), "true");
    const std::string wish = pack + (collect ? "1" : "0");
    if (wish == shown) return;
    shown = wish;
    const std::string folder = on || collect ? std::string(bof3_folder()) + "pictures/" + (on ? pack : "My pack") : "";
    char error[256] = "";
    if (!gpu_hd_textures_configure(folder.c_str(), on, collect, error, sizeof error))
        std::fprintf(stderr, "bof3: picture pack \"%s\": %s\n", pack.c_str(), error);
}
