# Clash of Clans screen flow, mapped on the live game (BlueStacks, 1920x1080, TH17-ish account), 2026-12-18
Coordinates are FULL-RES (1920x1080). Frames: captures/nav_NNNN_*.png (git-ignored, they show the account); log: captures/log.md.
Rule while exploring: no gems, no purchases, nothing account-related; resources only when needed (Find a Match = 1,800 gold).

## Home village (revamped UI)
Battle (125,965) bottom-left; Build (1795,965) bottom-right; Magic Items (1448,1005) + backpack (1598,1005) next to Build; Shop (1818,540);
profile/Town Hall portrait top-left (100,120); trophy/league badge (85,290); chat (105,540); clan war crossed-swords timer (105,705);
star-bonus bar above Battle (125,830) (tapping it opens the Battle menu too); event tray bottom-centre (580,1000) with collapse arrow (700,1005).
Resource bars top-right: gold, elixir, dark elixir, gems (955), shield timer. Resource numbers read OK with Apple Vision.

## Battle menu (tap Battle) — 3 tabs at top: Multiplayer (190,85) | Single Player (562,85) | Practice (982,85)
- Multiplayer: left card "Battle" with **Find a Match 1800 gold** (294,795), battle-log note icon (165,240); right card **Ranked Battle** (attacks 18/18, time left, rank), Edit Army (150,1020) bottom-left, Star Bonus bar.
- Single Player: goblin map, 270/270 stars, "Attack" button (nothing to gain).
- Practice (19/19): list of preset-army levels per Town Hall, each "Attack!" (cost 0). FREE and safe: best place to record battle/end screens.

## Pre-battle army review (after Find a Match)
Full-screen "My Army" panel (heroes 4/4 with pets+equipment, troops 352/352, spells 11/11, sieges 3/3, CC contents) with tabs My Army (385,108) | Saved Recipes (960,108) | Cookbook (1498,108), close X (1854,97), and a green **Attack!** (1695,960). Pressing Attack! starts the search.
- Saved Recipes: named armies each with Use / Edit / Share (e.g. "loot bot" = Electro Dragons + minions). This is how the bot selects an army by name. Cookbook = community armies (Use/Save/Guide).

## Search and scouting
1. "Searching for opponents..." (magnifier, Return Home button bottom-left (130,950)). Cost taken here (22,095,631 -> 22,093,831).
2. Scouted base: top-left opponent name + league badge; "Loot Available 2x:" gold / elixir / dark elixir with numbers (e.g. 1 088 806 / 1 084 218 / 16 806, 2x = event doubling icons); top-centre "Battle starts in: NNs"; bottom-right **Next 1800** (1750,780); **End Battle** red (135,843); Boost Heroes (375,830); army bar along the bottom (troops, spells, heroes, siege; scrolls). Resource bars top-right.
3. End Battle from scouting returns straight home with no dialog and no trophy change (shield stayed). Transition took >4 s: wait for the next screen, never a fixed time.

## In battle (Practice "Giant Smash" shown; multiplayer is the same layout plus timer)
Army bar bottom: tap a card (Giant (375,975), Wall Breaker (492,990), Goblin (607,990)) then tap the map outside the red outline to deploy one unit per tap; card count drops (x13 -> x10), depleted cards turn grey (x0). Top-left "Available Loot", bottom-right "Overall Damage NN%". **End Battle** (135,843) -> dialog "End Battle?" with Cancel (747,693) | Okay (1167,693).

## End of battle
Banner (Defeat / Victory) with 3 stars, "Total damage NN%", "Troops expended", buttons **Play Again** (680,800) and **Return Home** (970,807). Return Home -> village.

## Gotchas
- Screen "settled" detector fires early on static loading screens; use state recognition.
- Hit areas of buildings extend past sprites; never tap by eye on the village.
- Practice battles end screen says Defeat for <50% damage with no consequences.

## Build menu (tap Build (1795,965)): right-hand panel, close X (1885,33)
Header "Buildings & Heroes"; in-progress upgrades pinned on top (name + green progress bar + time left), then "Filtered" list sorted by cost (name, time, cost icon);
4 tabs at the bottom with free-builder counters: Buildings & Heroes (1467,1002) 2/6 builders | Army Upgrades (1597,1002) 0/1 | Hero Equipment (1722,1002) | Hero Pets (1855,1002).
Hero Equipment replaces the resource bars with ore currencies. Layout editor (hand icon, 1305,855) appears while Build is open. NEVER tap list rows (they start upgrades).

## Profile (tap portrait (100,120)): 6 tabs along the top
My Profile (322,90) | My Clan (562,90) | Clans (802,90) | Social (1042,90) | Inbox (1280,90) | Settings (1518,90); close X (1678,87).
- Settings: Supercell ID "Open", music/sound sliders, Language, Privacy/Terms/Credits/Help, **More Settings** (967,954).
- More Settings: **Delete Account** and **Change Name** are the TOP two rows (off-limits), then Personal Offers, Show Only Relevant Reinforcement Requests, Snow, Higher Frame Rate (all toggles; left as found: Offers On, others Off). Back arrow top-left (147,93).
- My Clan: clan card (name, tag, war league, members 39/50), sub-tabs Home Village / Builder Base / Clan Capital, War Log, **Leave** (never tap).

## Chat (tap chat button (105,540)): left panel
Clan chat with header (clan name, Online n/39); request messages show "Requested:" troop card + "Donate" button (572,378) + the CC fill (55/60 troops, 4/4 spells, 2/2 sieges); a Clan War card with "Go!" (1140,735); bottom bar: message box, emoji, friendly-challenge, **request troops** castle+ button (654,1025). Collapse arrow (787,487).
- Donate dialog = **"Donation Resource"**: troops are paid FOR WITH RESOURCES (a Giant = 9,000 elixir; gem tab on the right, never tap). Donate Troops 0/60, Donate Spells 0/4, "Donated Troops and Spells" strip. Closed with Android BACK (key 4), which works for popups.
- War "Go!" opened the war map in **War Spectator** mode (not in this war): clan header with stars, "Battle Day 2h 4m", War Details (1795,960), Return Home (123,960), Home arrow (1775,555).

## Home screen floating labels
"Request" (Clan Castle), "Collect" (left), "Upgrade", "Pet Upgrades", coin/elixir/dark bubbles over collectors = ready-to-collect. Camera zoom/pan differs after each return home (the bot must zoom out itself: needs 2-finger pinch).
Android BACK on a popup closes it; never press BACK on the bare village (exit prompt).

## Builder Base (boat: home (345,840) -> BB; BB boat sits at the top shore, pan with swipe 900,350->900,750 then tap it (1635,510))
Night map. Own currencies: gold/elixir 6,500,000 each (cap), gems; builders 2/2, lab 1/1; Battle button shows stars (4/11). Trophy badge shows 4628.
BB **Battle** (125,965) -> "Start Attack" dialog: your troops row, "All defenses ready", league (Platinum League II, 4628), **Find Now!** (1425,705), Edit Army, close X (1630,198). Not fought yet.

## Shop (button (1818,540)): PURCHASE SURFACE, bot must never enter
Opens on Offers with real-money prices ($4.29 Gold Pass ... $7.99); 6 tabs along the top; close X (1845,70) or Android BACK. Mapped only to mark it off-limits.

## Magic Snacks / Magic Items
Box button (1448,1005) = **Magic Snacks** popup ("3x Defense 8/9", "2x Loot Active": the 2x icons next to loot numbers while scouting).
Backpack (1598,1005) = **Magic Items** inventory (tabs Magic Items | Emotes; potions/books/rings with N/5 counts); close X (1817,135) or BACK.

## Event tray / Events
Bottom-centre tray: Event Hub calendar (475,1002, red pip), news/inbox (580,1002), collapse arrow. Event Hub = list of event cards with time left and "Go!" (Craft Event, Raid Weekend, Winter Warden, Dark Wood Queen, Wild Champion, Jingle Prince...). Close X (1583,78). No Clan Games active today.

## Camera
- swipe() verified live (pans the village/BB). **pinch(cx,cy,r0,r1)** two-finger verified live: pinch 960,540 450->120 zooms OUT to the full-village view (`device/scrcpy.py`; nav command `pinch`). Use it as zoom_out().
- After returning home the camera keeps whatever zoom/pan it had; always zoom out before reading village positions.

## Collectors (verified live)
Ready-to-collect bubbles float over collectors/storages (gold coin, pink elixir drop, dark drop). **One tap on any one bubble of a type collects ALL of that type**
(gold 22,093,831 -> 22,207,987 with one tap and every coin bubble vanished; same for elixir +114,380 and dark +1,299). Module = find one bubble per type (template per bubble icon), tap, verify the resource number rose.
Home label buttons seen: "Collect" (3x, far left (285,340) full-res: likely the loot cart or reward), "Request" (Clan Castle), "Upgrade" (centre), "Pet Upgrades".

## Request Reinforcements (chat -> castle+ button (654,1025))
Dialog shows CC capacity (troops 55/55, spells 4/4, siege 1/2), the current recipe's units, a message box (default "ThankX"), **Cancel (745,742)** | **Send (1170,742)**. Cancelled, nothing posted. Clan Capital entry NOT found yet (Event Hub card has no Go button).

## Home HUD facts (live, fullscreen)
- Builders/lab counters bottom-right above Build: "2/6  0/1" = builders free/total, lab free/total (OCR box (1680,790,1920,880) -> `vision.ocr.read_builders`). Tapping it opens the Build panel "Buildings & Heroes": top = running upgrades (green bars + time left), below = upgrade candidates with cost (e.g. Firecracker Tower x2 32,000,000 gold). Close X (1885,33). Never tap list rows.
- The left "3x Collect" dashed label sits over a cart-like object at (285,385); tapping the label or the cart did nothing visible (not understood yet; maybe a timed reward). The Clan Capital button exists on the My Clan page (Home Village | Builder Base | Clan Capital row).
- First Apple Vision call loads its model: 28 s. Call `vision.ocr.warm_up()` at start.
- `modules/home.py`: `collect_all` (re-checks `home` after every tap, fresh spot per kind) and `zoom_out` (needs two unchanged pinches in a row). Both verified live in fullscreen.

## Army status read (live, `modules.home.army_status`, 2.2 s total)
home -> Battle (125,965) -> Edit Army (150,1020) -> My Army screen: counters heroes 4/4 (30,220,160,270), troops 352/352 (820,225,1010,275), spells 11/11, siege 3/3, Clan Castle row troops/spells/siege 55/55 4/4 1/2 (OCR `vision.ocr.read_army`, siege icon reads as a stray glyph, handled).
Army X (1854,97) -> back to the Battle menu (NOT home); the Battle menu has no X: a tap on the dimmed area outside the panel (1885,85) closes it to home.
Army "ready" = every counter at max (cur == max) -- the farm loop's go/no-go before searching.

## Event tray (bottom-centre) icons
1st (475,1002) Event Hub list; 2nd (580,1002) full-screen **Season Calendar** (CWL, Mass Troops, Craft Event, Clan Games 22-28 Dec, ...; tabs News/Creators/Esports; close X (1820,65)); arrow = collapse. Clan Games runs 22-28 Dec: the clan-games module cannot be explored before then.
## Stray-tap lesson
Tapping the "Request" label over the Clan Castle selected the Town Hall (undimmed action bar Info/Change Troop/Inventory/Change Scenery/Chief's Journey). State `building_selected`; deselect on uniform grass (`vision.home.empty_ground`).

## Upgrades (live, user allowed spending resources; never gems)
- Build (1795,965) -> panel "Buildings & Heroes": top = running upgrades (name + time), then "Filtered" candidates sorted by cost DESCENDING (cheap ones at the bottom; scroll with swipe (1650,800)->(1650,250)). Row = name, time, cost + currency icon (gold coin / pink drop = elixir / black drop = dark). Gold Storage costs elixir, Elixir Storage costs gold.
- Tap a row (x~1568) -> dialog "Upgrade X to Level N?": time panel bottom-right ("Upgrade time"), TWO confirm buttons: LEFT = Hammer of Building (magic item, never), RIGHT = pay with resources at (1345,937) showing the cost. Verified: Spring Trap L1->2 130,000 gold 1 h, Air Defense L3->4 500,000 gold 12 h; resources dropped by exactly the cost, builders free 2->1->0. Camera zooms to the building afterwards (to_home pinches out and deselects).
- Tap a running building -> action bar Info | Cancel | Finish Now (19 GEMS, never) | Finish Now (magic book, never). Cancel -> "Stop upgrade?" dialog, only 50% refunded: Cancel (747,693) keeps it, Okay (1167,693) stops it. Not used (a wasted 50%).
- An unaffordable row would open a "buy with gems" dialog: `modules/upgrade.py` checks free builder (OCR "n/6"), affordability in the row's currency, and that the pay button shows exactly the row's cost before tapping.
- Group rows ("Wall x 9", "Firecracker Tower x 2") are skipped for now (their dialog was not mapped).

## Attacking (live, 2026-12-19, real multiplayer attack; user rule: never use Saved Recipes, edit the current army)
- Battle (125,965) -> Multiplayer tab (190,85) -> Find a Match (294,795) -> "My Army" review (current army; Attack! (1695,960)) -> searching (~1 s) -> scout screen ~3 s after Attack!. Cost 1,800 gold taken at search. Scout: loot read by `read_loot`, "Battle starts in 30s" (the first deploy starts the battle; the screen then says "Battle ends in 3:00" and the End Battle button becomes **Surrender**).
- **Deploying: swipe only pans the map. A press-and-hold at one point (swipe with identical start/end, 600 ms chunks) deploys about 6 units/s.** Card turns grey (x0) when empty: `armybar.empty`. Troops: tap card (x, 990), then hold on the map outside the red zone. Heroes/siege: tap card, tap map once each. The xN badge is not OCR-readable (4/10): the bot deploys until grey.
- Army bar: first block (troops) on a grid, card centres 74 + 116k at y 990; then siege (~1252), 4 heroes (~1383, 1500, 1617, 1733), then spells behind a scroll arrow (1895,1000). Never tap the green arrow badges (hero/siege swap) or Boost Heroes.
- Result (multiplayer): banner + stars + damage, "You got" gold/elixir/dark (2x snack/event multiplier + league bonus), troops expended, Return Home (960,937). Practice result: Return Home (970,807).
- After Return Home Android shows **"Rate Clash of Clans"** (LATER (555,642) / NEVER / REVIEW): state `rate_dialog`, closed with LATER.
- First real attack: base with loot 281k gold / 2.98M elixir / 14k dark; deployed all 10 troop cards at one point on the left edge (all emptied in ~25 s), siege + 4 heroes, 1 star at 59%: +163,118 gold, +919,041 elixir, +4,350 dark (plus 89% league bonus 347k/347k/2.6k, already inside the resource totals). Shield timer kept counting down (it did not reset). Home counters read 352/352 troops, 11/11 spells, heroes 4/4 immediately after: the Edit Army counters show the composition, not stock, so they do NOT prove the army is trained.

## Edit the current army (live 2026-12-19; user rule: edit the current army, never Saved Recipes)
- Battle (125,965) -> Edit Army (150,1020) opens "My Army": 4 hero cards (left), troop block (10 cards at 352/352), spells (11/11), siege (3/3), Clan Castle block (troops + spells + siege; used CC units are greyed after an attack and need a new request), buttons Boost Army / Boost Heroes (never) and a Request-troops castle button. Edits apply instantly, no confirm; X (1854,97) leaves edit mode, X again closes.
- Tap a troop card -> edit mode (`army_edit`): every card wiggles and gets a red "−" badge at its top-right (card 1: (957,315)); tapping it removes ONE unit (352 -> 347 for a 5-space unit, a red "!" appears next to the counter). A drawer opens at the bottom with every unit: sections Squads | Elixir Troops | Dark Elixir Troops | Super Troops (scroll horizontally, swipe at y=870), each card = icon, level badge (bottom-left), housing space (bottom-right), blue "i". Cards that no longer fit are grey; tapping a coloured card adds one unit. Verified: remove one 5-space unit then add it back -> 352/352 and x2 again.
- The army counters stay full after attacks: the home army is replenished automatically here, so the bot does not train; only Clan Castle contents need a request.
- Star Bonus Snack Pack: after a battle that earns stars a pack scene appears (`snack_pack`: tap the pack (960,500)), then `snack_reveal` ("2x Battle Bake ... delivered to the Temporary Storage", Continue (940,918)). Both are closed by `to_home`. Result: Magic Snacks box badge, star bar 4/5.

## Battle speed button (user request, verified live 2026-12-19)
- A green "1x" button appears on the right edge (centre (1840,560)) late in a battle (once the screen reads `battle`, about 60-130 s in; not at the start). **One tap = 4x; a second tap = back to 1x** (so tap exactly once per battle). `modules/attack.speed_up` taps only when the label template reads 1x (templates/battle/speed_1x.png, speed_4x.png); an unreadable label is never tapped. Live: tap -> label 4x, battle ended at 127 s vs 150-165 s at 1x.
- After Return Home the game can show the Star Bonus popup (5 stars, free Claim (960,847)) and the Snack Pack scene (tap the pack until it opens, then Continue) about 2 s later; `nav.settle_home` waits for them. The resource bar's fill edge can split one number into two OCR lines (fixed in `read_resources`).
