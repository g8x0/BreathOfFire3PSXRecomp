#pragma once
#include <cstdint>

enum Bof3Memory { MEMORY_DESCRIPTIONS, MEMORY_COMPASS, MEMORY_WARP };    /* 32 KB, 256 bytes, the rest */

/* Where a use has its memory, 0 while the game has not started. */
uint32_t bof3_memory(Bof3Memory use);
uint32_t bof3_packet_memory();                          /* 12064 packets of 40 bytes that the picture chip can read */
