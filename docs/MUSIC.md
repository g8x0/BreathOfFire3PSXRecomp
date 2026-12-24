# Making a music pack

A music pack is a folder with recordings, each named after the number of the song it stands in for:

```
music/
  My piano pack/
    1 McNeil.ogg
    5.flac
    109 - Battle.mp3
```

The number is the first one in the file name. Songs that are not in the pack are played by the game as always, so a pack may hold a single song.

- **Files:** FLAC, OGG (Vorbis), MP3, WAV, and MSU-1 `.pcm` (there the number comes last: `bof3-109.pcm`).
- **Loops:** without marks a song starts over when it ends. To loop from the middle, add `LOOPSTART` and `LOOPLENGTH` (or `LOOPEND`) to the file's tags, counted in samples. The loop points of a WAV and of a `.pcm` file work too. Use OGG, FLAC or WAV for loops: MP3 leaves a short gap.
- **Volume:** the game still sets it, so its fades work. Make your songs about as loud as each other.
- **Battles:** the song of the place goes on afterwards where it was, as in the game.
- **To share it:** zip the folder. Players add it in the launcher, on the Packs page, or unpack it into `music` beside the game. Only share recordings you may share. Packs with the game's own music do not belong here.

To hear which song is which, open the settings menu in the game (Esc) and look at the Jukebox page. It uses the same numbers and marks the song that is playing.

## The songs

The disc has no titles for its songs. These names say where they are heard.

| Number | Where it is heard | Repeats |
|---:|---|---|
| 1 | McNeil and Urkan Tapa | yes |
| 2 | McNeil in trouble, contest trips | yes |
| 3 | Title and opening scenes | yes |
| 4 | The whelp awakes | no |
| 5 | Cedar Woods | yes |
| 6 | Dauna Mine, the opening | yes |
| 7 | Dauna Mine, the workers | yes |
| 8 | The house in Cedar Woods | yes |
| 9 | The house: rest | yes |
| 10 | Teepo in Eden | yes |
| 11 | McNeil Manor courtyard | yes |
| 12 | Bunyan arrives | no |
| 13 | Balio and Sunder at the house | yes |
| 14 | Waking up at Bunyan's | yes |
| 15 | The burned house | yes |
| 16 | Memories of the house | yes |
| 17 | The farm, the Plant and the oasis | yes |
| 18 | Leaving the manor | yes |
| 19 | Farm, a short piece | yes |
| 20 | World map as a child | yes |
| 21 | Mikba's checkpoint | yes |
| 22 | Out in the fields | yes |
| 23 | World map as an adult | yes |
| 24 | The ambush in Yraall | yes |
| 25 | Ambush, second part | yes |
| 26 | Syn City and Genmel | yes |
| 27 | Syn City, second song | yes |
| 28 | Caves and catacombs | yes |
| 29 | The hunt for the Nue | yes |
| 30 | The Nue's cubs | yes |
| 31 | Mount Glaus and Mount Boumore | yes |
| 32 | A short piece from Mount Glaus | no |
| 33 | On the roof | yes |
| 34 | Sneaking up on the manor | yes |
| 35 | Inside McNeil Manor | yes |
| 36 | Ghosts in the manor | yes |
| 37 | The heist in McNeil | yes |
| 38 | The manor's roof | yes |
| 39 | Fishing spots | yes |
| 40 | The railcar at the title | yes |
| 41 | The railcar, second part | no |
| 42 | Waking up as an adult | yes |
| 43 | Ogre Road and Steel Beach | yes |
| 44 | Wyndia, the town | yes |
| 45 | Wyndia Castle | yes |
| 46 | A short piece at the balcony | yes |
| 47 | The honey balcony | yes |
| 48 | The Myrneg road and the contest fights | yes |
| 49 | Momo's tower | yes |
| 50 | Momo joins, the guild | yes |
| 51 | Momo's rocket and the gorge | yes |
| 52 | Trouble at the tower | yes |
| 53 | The rocket starts | yes |
| 54 | The castle's basement | yes |
| 55 | Prison in Wyndia Castle | yes |
| 56 | The mountains: Myrneg, Levett, Zublo | yes |
| 57 | Mountains, second song | yes |
| 58 | The dump and Caer Xhan | yes |
| 59 | Peco is born | yes |
| 60 | After the dump | yes |
| 61 | A short piece | no |
| 62 | Night camp | yes |
| 63 | Rhapala | yes |
| 64 | The fairies' casino | yes |
| 65 | The lighthouse and the coast | yes |
| 66 | Before the dolphin fight | yes |
| 67 | The checkpoint bridge | yes |
| 68 | Maekyss Gorge | yes |
| 69 | Strong foes: Gisshan and others | yes |
| 70 | Machines and factories | yes |
| 71 | The Contest of Champions | yes |
| 72 | The contest calls | yes |
| 73 | The fight with Garr | yes |
| 74 | After the fight with Garr | yes |
| 75 | Angel Tower | yes |
| 76 | Angel Tower, second song | yes |
| 77 | A short battle piece | yes |
| 78 | Garr's memories | yes |
| 79 | The desert and Angel Tower outside | yes |
| 80 | Yggdrasil | yes |
| 81 | Training with Beyd | yes |
| 82 | The duel with Zig | yes |
| 83 | Durandal and Emitai's house | yes |
| 84 | Gaist, and the warp on Boumore | yes |
| 85 | Mount Zublo | yes |
| 86 | The way into the tidal caves | yes |
| 87 | Dauna Mine | yes |
| 88 | Dauna Mine, second song | yes |
| 89 | Station sounds | yes |
| 90 | Station sounds, second part | yes |
| 91 | Junk Town, Parch and the cliff | yes |
| 92 | At sea with Zig | yes |
| 93 | The map of Steel Beach | yes |
| 94 | The guild's dock and boats | yes |
| 95 | The Black Ship | yes |
| 96 | Dragnier | yes |
| 97 | Caer Xhan and Myria Station | yes |
| 98 | The chimera | yes |
| 99 | Camps of the adult party | yes |
| 100 | Kombinat | yes |
| 101 | Myria Station, the last halls | yes |
| 102 | The talk before the end | yes |
| 103 | The fairy village | yes |
| 104 | A short piece at camp | no |
| 105 | The fairy village, second song | yes |
| 106 | The Black Ship sails | yes |
| 107 | The Desert of Death | yes |
| 108 | Teepo and Myria | yes |
| 109 | Battle | yes |
| 110 | Battle won | yes |
| 111 | Battle, second song | yes |
| 112 | Boss: the Nue's cave and the bully | yes |
| 113 | Boss | yes |
| 114 | Boss: Dragon Lord | yes |
| 115 | Dragon Lord, the scene | yes |
| 116 | The last battle | yes |
| 117 | The ending | no |
| 118 | The ending, second song | yes |
| 119 | The opening movie's demo | yes |
