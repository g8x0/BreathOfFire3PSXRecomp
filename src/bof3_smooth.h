#pragma once
#include <cstdint>

/* Before a list is sent: names what is in it (see bof3_smooth.cpp). */
void bof3_smooth_list();

/* A packet that stays in the lists of one of the two pictures until that picture's tiles are drawn anew, and its name. */
void bof3_smooth_packet(uint32_t buffer, uint32_t at, uint32_t name);
void bof3_smooth_forget(uint32_t buffer);
