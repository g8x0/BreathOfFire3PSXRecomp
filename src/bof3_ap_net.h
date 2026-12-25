#ifndef BOF3_AP_NET_H
#define BOF3_AP_NET_H

/* Archipelago network client (src/bof3_ap_net.c): one worker thread speaks the Archipelago protocol over a
 * libcurl WebSocket and keeps the shared state below; the game thread reads and writes it through these calls,
 * each a short locked copy, so the game never waits on the network. */
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct Bof3ApNetConfig {
    char host[256];        /* "host", "host:port", or a ws:// / wss:// URL */
    int port;              /* used when host has no port */
    char slot[64];
    char password[128];
    char game[64];         /* "Breath of Fire III" */
    char uuid[40];
    int version[3];        /* the Archipelago version this client speaks */
    int deathlink;         /* start with the DeathLink tag */
} Bof3ApNetConfig;

enum {
    kBof3ApNet_Off,
    kBof3ApNet_Connecting,  /* no socket yet, or between attempts */
    kBof3ApNet_Room,        /* RoomInfo arrived, Connect sent */
    kBof3ApNet_Connected,   /* Connected arrived: slot known, items flowing */
    kBof3ApNet_Refused,     /* ConnectionRefused: will not retry until restarted */
};

typedef struct Bof3ApNetItem { int64_t item, location; int player, flags; } Bof3ApNetItem;
/* item.player: whose world the item lies in; receiver: who gets it. */
typedef struct Bof3ApNetHint { Bof3ApNetItem item; int receiver; } Bof3ApNetHint;

void Bof3ApNetStart(const Bof3ApNetConfig *cfg);
void Bof3ApNetStop(void);

/* The state and a one-line description ("Connected as Ryu", "Refused: InvalidSlot", ...). */
int Bof3ApNetStatus(char *text, size_t cap);
/* Waits up to ms for RoomInfo; returns 1 and the room's seed name when it came. */
int Bof3ApNetWaitRoom(int ms, char *seed_name, size_t cap);
int Bof3ApNetSlot(void);                       /* our slot number, 0 before Connected */

/* Every item the server has sent this slot, in its order (ReceivedItems). */
int Bof3ApNetReceivedCount(void);
int Bof3ApNetReceived(int index, Bof3ApNetItem *out);

/* The item placed at one of our locations (LocationScouts at connect). */
int Bof3ApNetScout(int64_t location, Bof3ApNetItem *out);
/* Names from the data package and the room: 0 when unknown. */
int Bof3ApNetItemName(int64_t item, int player, char *out, size_t cap);
int Bof3ApNetLocationName(int64_t location, int player, char *out, size_t cap);
/* The next new hint about our items or our places; 0 when there is none. */
int Bof3ApNetTakeHint(Bof3ApNetHint *out);
int Bof3ApNetPlayerName(int player, char *out, size_t cap);
int Bof3ApNetPlayerGameIs(int player, const char *game);

/* Locations the game found checked (sent now if connected, and again after every reconnect). */
void Bof3ApNetCheckLocations(const int64_t *ids, int n);
/* The goal was reached: StatusUpdate CLIENT_GOAL, now and after every reconnect. */
void Bof3ApNetGoal(void);
/* The locations to scout after Connected (all of this game's locations in the player's ROM). */
void Bof3ApNetSetScoutList(const int64_t *ids, int n);

/* 1 when the room has this location for our slot, 0 when it does not, -1 before the first Connected. */
int Bof3ApNetLocationInRoom(int64_t location);
/* The slot's death_link option from slot_data: 1 / 0, -1 when unknown (not connected yet, or an older world). */
int Bof3ApNetSlotDeathLink(void);
/* DeathLink: switch the tag (ConnectUpdate when connected), send our party's fall, and take one from someone
 * else (1 with its source and cause, once each). */
void Bof3ApNetSetDeathLink(int on);
int Bof3ApNetDeathLink(void);
void Bof3ApNetSendDeath(const char *cause);
int Bof3ApNetTakeDeath(char *source, size_t scap, char *cause, size_t ccap);

#ifdef __cplusplus
}
#endif

#endif
