# Where each set stands

3D Movie Maker has 12 sets ("backgrounds"). This tracks which ones have been
rebuilt in 3D. Nothing counts as done until it has been through rounds of
notes, and "done for now" can always be reopened.

Update this file whenever a set changes status. Steve decides when a set is
done for now.

## Done for now

| # | Set | Name in the game files | Code |
|---|---|---|---|
| 10 | Airplane cabin | `AD-Airplane` | `airplane/` |
| 8 | Mansion dining room | `HH-Dining` | `dining/` |
| 11 | Blank scene: black, white, blue sky or stars | `GE-Black` | drawn by the player, `viewer/scene.html` |

## Started, needs more iteration

| # | Set | Name in the game files | Code | What's left |
|---|---|---|---|---|
| 3 | Jungle valley | `AD-Landscape` | `valley/` | The village and clearing are close. The cantina (its chairs are missing) and the ruins are simplified. The cave cliffs, rope bridge and palms aren't built. |
| 4 | Jungle hut, inside | `AD-Hut` | `hut/` | First version, built from all 14 cameras. It needs a round of notes. The jungle and ruins outside its windows and door are simple stand-ins. |
| 9 | Mad scientist's lab | `HH-Lab` | `lab/` | First version, built from all 8 cameras. It needs a round of notes. |
| 0 | City street, alley and park | `MY-Street` | `street/` | First version, built from all 32 cameras. The alley and the restaurant are closest. Simplified: the shop windows' contents, the upper floors, the carvings and the skyline's towers. It needs a round of notes. |

## Not started

Scenes in these sets play on an empty stage for now.

| # | Set | Name in the game files | Cameras |
|---|---|---|---|
| 1 | Shopping mall | `MY-Mall` | 17 |
| 2 | Diner with the cow-print booths | `MY-Rest` | 14 |
| 5 | Lava cave | `AD-Cave` | 7 |
| 6 | Haunted mansion and graveyard, outside | `HH-Exterior` | 21 |
| 7 | Haunted mansion, inside: hall, kitchen and library | `HH-Interior` | 27 |

The # is the background's number in `content-files/bkgds.3cn`, which the
tools take as an argument. The names there end in "Background".
