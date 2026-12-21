# Christmas Platinum — Archipelago

## One-click setup (recommended)

1. Install Archipelago 0.6.7 or newer.
2. Remove the normal Platinum world if you have it (`pokemon_platinum.apworld` in `custom_worlds`),
   then double-click `christmas_platinum.apworld` (or copy it into `custom_worlds`).
   This is the Pokémon Platinum world v0.2.2 with the Christmas changes built in. It still counts as
   the "Pokemon Platinum" game, so your seed and the multiworld work as normal. The person generating the multiworld can keep the normal world.
3. When you get your `.applatinum` file, open it with the Archipelago Launcher ("Open Patch").
   The first time, pick your US Pokémon Platinum dump (Rev 0 or Rev 1).
4. The `.nds` it makes is already the Christmas version. Play it in EmuHawk with the BizHawk client
   as normal.

To go back to normal Platinum, remove `christmas_platinum.apworld` and reinstall the official Platinum `.apworld`.

## Manual alternative


For the Archipelago **Pokémon Platinum** world (ljtpetersen/platinum_archipelago, v0.2.x).
Archipelago only accepts an unmodified ROM, so the Christmas look is added *after* Archipelago
has patched your seed.

1. Patch your seed as normal (open the `.applatinum` with the Archipelago launcher / BizHawk client).
   You get an `.nds` next to the patch file.
2. Install the two Python packages once:

       pip install ndspy bsdiff4

3. Run the layer on that `.nds` (keep the two `.zip` files next to the script):

       python christmas_ap_layer.py "AP_..._P1_YourName.nds" "Christmas_Platinum_AP.nds"

4. Load `Christmas_Platinum_AP.nds` in EmuHawk instead of the original and connect the BizHawk
   client as usual.

Story clock: in-universe it is Christmas Eve, and the time of day follows your badges instead of
the DS clock (minutes still tick; the date and weekday are untouched):

| Badges | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| Hour | 08:00 | 10:00 | 12:00 | 14:00 | 16:00 | 17:00 | 19:00 | 21:00 | 23:00 |

After you beat Cynthia and enter the Hall of Fame it becomes Christmas Day, 09:00.
Lighting, day/night Pokémon and anything else that reads the clock follow this.

Post-game: after the Hall of Fame, Dan, Sean and Alisdair are spending Christmas Day in the
player's house in Twinleaf (downstairs, by the rug). Talk to them for their Christmas greetings.

Christmas Eve story: Professor Rowan opens on Christmas Eve, Team Galactic is stealing every
present in Sinnoh before morning, and the rival, Galactic, gym leaders, Elite Four and Champion
all have new battle lines that follow the night through to Christmas Day.

What it adds: snow-covered ground, trees and roofs outdoors, frosty lighting, heavy snowfall on
outdoor routes and towns (no battle Hail), snowy plain/forest battle backgrounds, festive town
small talk, trainer battle lines, Poké Mart and nurse lines, town signs and flavour item
descriptions.

Route 201 keeps its snowy look but has no falling snow: falling snow there hangs the game when
the starter battle begins.

What it never touches: items, locations, encounters, trainer parties, species, moves, events or
anything else the seed changes. Each part is only applied if that part of the ROM is exactly
Archipelago's base version; anything else is skipped and reported.
