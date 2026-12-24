# Read aloud and captions

A voice of your computer can read the game's text: conversations, questions with their answers, shop talk, what happens in battle, whose
turn it is, the command under the cursor, and level-ups. Captions show the same text again in large plain letters at the top of
the picture. Either works without the other. Both are off at first.

Rows: **Reading**, in the launcher and in the settings menu of the game (Esc). They apply at once.

| Setting | `bof3.ini`, `[voice]` |
|---|---|
| Read text aloud | `read` |
| Voice: every voice installed in Windows, old and new | `name` |
| Voice speed: slow, normal, fast, fastest | `speed` |
| Voice volume | `volume` |
| Captions | `captions` |

- A page is read when it opens, at any text speed. The next page cuts it off. The game never waits for the voice.
- The few lines the original speaks itself stay as they are.
- It reads the original English game and hacks in English. In a translation it is off, because its letters are not known to the reader.
- Lists in menus (items, skills, status) are not read.
- More voices: Windows settings, Time & language, Speech.
- Linux: the text goes to the desktop's own reader (speech-dispatcher, the `spd-say` command), which also chooses the voice. Without it nothing is read; captions work. Not tried on a real Linux desktop yet.

How it works: `src/bof3_voice.cpp`. Nothing in the game is changed.
