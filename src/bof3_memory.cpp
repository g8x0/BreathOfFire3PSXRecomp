/* Memory of our own, next to the game's. A saved state only loads where exactly as much has been taken, so it is one
 * block of a fixed size, taken when the game starts, whatever the options say. New uses get a place inside it. */
#include "bof3_memory.h"
#include "cpu_state.h"
#include "func_override.h"
#include "mod_plugins.h"
#include <cstdio>

extern "C" int psx_mod_gpu_dma_memory_contains(uint32_t address, uint32_t bytes);    /* the toolkit's memory.c */

namespace {
constexpr uint32_t kInitRuntime = 0x8014ACA0;          /* SYS_InitRuntime: once, when the game starts */
constexpr uint32_t kBytes = 0x10000, kPacketBytes = 40 * (2 * 6000 + 64);
constexpr uint32_t kStart[] = {0, 0x8000, 0x8100};     /* by Bof3Memory */
uint32_t s_block, s_packets;

int reserve(CPUState *) {
    if (s_block && psx_mod_gpu_dma_memory_contains(s_packets & 0x1FFFFFFF, kPacketBytes)) return 0;  /* else a restart took it back */
    s_block = psx_mod_alloc_guest_memory(kBytes, 16);
    s_packets = psx_mod_alloc_gpu_dma_memory(kPacketBytes, 16);
    return 0;
}

/* For the test robot, which loads a state before the game has got as far as starting. */
int command(const char *, char *reply, int cap) {
    reserve(nullptr);
    std::snprintf(reply, (size_t)cap, "%x", s_block);
    return 0;
}

struct Register {
    Register() {
        func_override_add("bof3.memory", kInitRuntime, reserve, FO_CREDIT_SELF);
        psx_mod_register_command("bof3.reserve", command);
    }
} s_register;
}  // namespace

uint32_t bof3_memory(Bof3Memory use) { return s_block ? s_block + kStart[use] : 0; }
uint32_t bof3_packet_memory() { return s_packets; }
