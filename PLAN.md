# GOBLIN v2 — LIVE plan (rules in CLAUDE.md: update this file with every slice of work)

## Now
**Make the bot usable unattended (user, 2026-12-20: "fix everything... make the whole bot actually usable").** The farm runs from the app
window: it starts BlueStacks and the game itself, attacks, upgrades walls to level 20 (one wall level per resource per round) and recovers
from problems. Proven live on 2026-12-20: started with BlueStacks closed; recovered from a missed scout screen. To prove next: a multi-hour
unattended run with the panel open (attacks, faults, recoveries). Forced faults passed on 2026-12-20: BlueStacks quit (the bot restarted it), capture
server killed mid-battle (first try found two recovery bugs, fixed; second try: one retry, battle finished, loot counted).
The user's run has `max_hours` 0 (until the walls are maxed); keep one builder free. Wall buying is proven live (2026-12-20, 80+ upgrades,
rounds report their own success, single-wall screen included). **Running again since 2026-12-20 19:20 (user asked).** At the 18:40 stop: 2 walls
L18 (-> 19, 8M) and 148 more to L20 (10M); level 20 is capped at 150 walls (see Findings). The user then spent storages by hand, so recount.
The farm now loads its saved army at the start of each run (the user plays with another army between runs); proven live 2026-12-20:
352/352 troops, 11/11 spells, Stone Slammer, deployed in the next attack. First wall round of this run (20:05): 5 walls, 46M (2 to L19, 3 to L20); about 142 left to L20.

**Publishing to GitHub (user, 2026-12-20):** one repo, `Rezwoan/G.O.B.L.I.N` (public): `main` = this bot, `legacy` = the first version. Made portable for it: RapidOCR
on Windows/Linux (both engines pass the suite), adb/emulator/sleep/process handling per system, `tools/doctor.py`, `/goblin-setup`.
Not yet run live on Windows or Linux. Never push `feature/phase0-device-layer`: its early commits hold unmasked name frames.

## Next (reorder freely when findings change things)
1. **Unattended soak**: read `logs/farm.jsonl` (`problem` lines) and `logs/problems/*.png` after each long run; every unknown screen becomes a state.
2. **Storage fill from the HUD**: the storage size is only estimated (largest amount seen); read the bar fill instead if it can be measured reliably.
3. **Panel**: clicked through in headless Chrome on a settings copy (2026-12-20): 8 pages, toggle, dropdown, preset, text field all save; no script
   errors. Stop buttons work through their endpoints. Not yet run from the window: Apply army.
4. **Attack quality**: spell timing and aim, deploy side chosen per base (today: left edge, other sides only if it is blocked), end the battle once the loot is taken.
5. Clan Castle / Star Bonus Treasury collect, Magic Snacks activation; hero / lab / building auto-upgrade policy (needs a user rule).
6. Own siege machines (check the Workshop), then re-enable the swap. Test the `upgrade:<name>` goal through the loop.
7. Play a session on Windows and on Linux (emulator 1920x1080, 320 DPI): the OCR and launcher paths have never met a live game there.

## Done
- 2026-12-18: analysed ACBot Basic v1.7.4 + acbot.site + promo video -> `reference/ACBOT-ANALYSIS.md`.
- 2026-12-18: decisions made (see Decisions below); BlueStacks Air + adb confirmed (see Phase 0 findings).
- 2026-12-18: **Phase 0 frames**: spiked 7 capture methods, chose adbutils `exec:screencap` raw = 185 ms, 6% CPU (`docs/research/screenshot.md`).
  Proof: `python -m device.adb <label> 10 0.2` saved 10 distinct frames (kept in scratch, only 2 committed: they are 2.8 MB each); `pytest -m live` passes.
- 2026-12-18: **Phase 0 vision**: template matching full-res gray in a ROI 0.6-3 ms (whole frame 11 ms); Apple Vision OCR 28 ms, 5/5 numbers right (`docs/research/ocr-and-matching.md`).
- 2026-12-18: repo + venv (Python 3.15.3, pinned `requirements.txt`) + pytest (13 offline tests green, 1 live test green); legacy GOBLIN moved to git-ignored `legacy/`.
- 2026-12-18: user enabled ADB in BlueStacks: full shell + push work; scrcpy stream measured at 30 fps / 0.11 ms frame() / 17% CPU, 6/6 starts OK (`docs/research/screenshot.md` row S).
- 2026-12-18: **Phase 0 GATE PASSED**: 10 frames saved; a tap landed where asked (X-Bow at (770,770) selected, empty grass deselected, resources unchanged); tap latency measured for 4 methods (`docs/research/input.md`); `device/scrcpy.py` = frame 0.1 ms + tap/swipe/key; 16 offline tests green.
- 2026-12-18: input throughput: scrcpy server takes >2000 taps/s, the game registered 0-20 ms holds and dropped none at 120 ms spacing; speed is not a limit (`docs/research/input.md`). `tools/watch.py` auto-recorder tested (0 false saves in 14 s idle, 2 saves for 2 real changes).
- 2026-12-18: **explored the live UI end to end for attack flow**: Practice battle (free) fully played, one real search (1,800 gold) ended without deploying: shield and trophies untouched; screens + coordinates in `docs/research/coc-flow.md`.
- 2026-12-18: first interrupt/recovery entry: inactivity dialog -> tap RELOAD GAME (607,642); detected on 2 independent captures and under 1-4 px screen shifts (the tap follows the match); 3 synthetic negatives only, REAL non-dialog frames still needed. Player name masked in committed frames (clan label over the castle was missed at first, fixed with tools/mask.py).

- 2026-12-18: **screen classifier** `vision/screens.py`: ordered table of 19 states (all anchors must match, `home` last), anchors = full-res gray templates in ROI +30 px, brightness guard (mean within 30 of the template, because TM_CCOEFF_NORMED ignores brightness and the dimmed Battle/Build buttons behind any popup scored ~1.0; real dimmed hits differ by 51-170, real undimmed hits by <=14). 4.4-9.6 ms per call, 149 offline tests green, live frame -> `home` in 9.6 ms. Unknown -> None (bot stops). Review found: 11 states rest on a single capture, `profile` also matches Settings (see Next 3), practice-only battle frames. Test frames are masked with `tools/mask.py` (account block + clan labels).
- 2026-12-18: explored Builder Base, Shop (off-limits), Magic Snacks/Items, Event Hub, request dialog, collectors (one tap per resource type collects all, verified +114k elixir), pinch/swipe verified live.

- 2026-12-18: **home village slice 1, all verified live in fullscreen**: `vision/ocr.py` (resources, builders/lab, army counters; Apple Vision, warm_up() because the first call takes 28 s), `vision/home.py` + `modules/home.py` (collect bubbles by shape+colour, `collect_all` re-checks `home` after every tap and cleared 6 gold/7 elixir/3 dark with one tap per type; `zoom_out` via pinch needs two unchanged pinches), `engine/nav.py` (`wait_for`/`go`, ignores the screen it tapped from), `army_status` (Battle -> Edit Army -> read -> back, 2.2 s). Reviewer found 1 high + 3 med issues in the first version; all fixed. 180 offline tests green.
- 2026-12-18: **go() bug found live**: after a tap the OLD screen is still returned by classify for a moment, so waiting for a set that contains the current state returns instantly; fixed by excluding the pre-tap state.

- 2026-12-18: `ocr.read_loot` on the real scouting screen: 1,088,806 / 1,084,218 / 16,806 read exactly through the "2x" cupcake icons (box (90,130,275,310)); intermittent finding: `army_status` once missed the Clan Castle row even after 4 retries (3 runs of 3 fine otherwise), callers must check the keys they need. The left "3x Collect" lollipop label did not react to taps on label, cart or flag (an event item, not understood, skipped).

- 2026-12-18: **home soak test passed**: `python -m tools.soak 12 45` = 12 ticks over ~10 min on the live fullscreen game, every tick ok and back on `home`, 0 failures; collected gold/elixir/dark bubbles whenever they refilled (dark bubbles refill about every 3 min), 3 army reads complete (5/5 counters). Test frames: second captures added for 6 single-capture states.

- 2026-12-18: **found live: Magic Snacks popup classified as `home`** (anchor `arrow` scored 0.87 on a second capture with the village behind it; popups that are not dimmed keep the home HUD intact). Fixed by anchoring on the two "i" buttons; second captures of shop, magic_items, magic_snacks added to the tests. Rule kept: an undimmed popup NOT in the table still reads `home` (shortcut comment in `vision/screens.py`); also never press Android BACK unless the screen is a known popup (BACK on bare home may open the exit prompt).

- 2026-12-18: `engine.nav.to_home` closes any known popup (shop/magic/events/build/profile*/battle menu/army/chat/war/BB dialog) with the verified close action, re-checking the screen after every step; 6 popups tested live (0.2-1.4 s each); refuses battle and unknown screens. `modules.home.tick` calls it first.

- 2026-12-18: **found live: a selected building (action bar Info/Upgrade/...) is undimmed and read as `home`**. New state `building_selected` (Info button, wide roi) + `vision.home.empty_ground` (most uniform all-grass 41 px window inside the village above the bar; picks the same patch I validated by hand) and `to_home` deselects with it; verified live. 245 offline tests. Lesson: tap spots on a REAL account must come from a look or a search, never from "probably empty" (I had tapped the Town Hall by aiming at the Request label).

- 2026-12-18: second review fixes (all applied, live-checked): `read_loot` assigns rows by y position (a missing gold row no longer relabels elixir as gold), stricter number/army patterns (a dropped digit fails, cur<=max), `nav.go(src=...)` refuses to tap from the wrong screen, `army_status` always ends with `to_home`, `tick` folds the final screen into `ok`; BACK via scrcpy `key()` verified live (comments fixed). Open (low): `tools/mask.py` only knows the user's own clan label and fixed boxes: scouting other bases needs a visual check of each frame before commit; `tick` itself has no offline test (soak covers it live).

- 2026-12-18: **request troops verified live** (`modules/clan.py`, chat -> Request -> Send; "ThankX" posted with the CC recipe). Found live: (1) during a clan war a **war card** pops over the chat every time (BACK closes card + chat; chat controls under it still work) -> state `war_card`, treated as chat; (2) pressing Request again during the cooldown opens **"Request Now!" = skip the wait for 18 GEMS**; state `request_cooldown` is known only so it can be closed with its red X, the flow stops there and `to_home` refuses any other tap. `to_home` correctly refused on the unknown dialog before the state existed.

- 2026-12-18: **disconnect for inactivity happened live** (the game idled while I was thinking, a few minutes): `to_home` now handles the "Anyone there?" dialog with the recovery rule (RELOAD GAME) and waits for a recognised screen; verified live (home again in 4 s). Consequence: the bot must send a harmless input every couple of minutes during any long wait (keep-alive), or expect this reload.
- 2026-12-18 (user correction): the 2x/3x/4x lollipop/cupcake things are **Magic Snacks from the daily Star Bonus** (permanent): 2 stars/day -> Snack Pack (mostly Battle Bakes), 5 stars -> loot + 2nd pack with a random snack; Battle Bake 2x/3x/4x multiplies loot of the next Home Village/Ranked battle (the "Loot Available 2x" on the scouting screen), Loot Cart Lolly x3 on the next 3 Loot Carts, Clan Castle Slice, Star Bonus Snack; a snack auto-activates after a 24 h countdown unless activated earlier (Supercell post "Stars, Snacks and Showing Off", 10 Nov 2026). The "3x Collect" label on the left of the village is therefore the Loot Cart with a Loot Cart Lolly (task: collect the Loot Cart; my taps on it did nothing, still to be understood). User also allowed upgrades and cancelling them (spend resources freely; no gems).

- 2026-12-18: **upgrades verified live** (user OK): `vision/build_list.py` (rows: name, cost, currency by icon colour), `modules/upgrade.py` (`start(dev, name_part)` with builder/affordability/price-on-button guards), states `upgrade_dialog`; started Spring Trap (130k gold, 1 h) and Air Defense (500k gold, 12 h), builders now 0/6 free. Both left running on purpose (cancel refunds only 50%). Bugs found live and fixed: deselect tap hit a trap on "uniform grass" while zoomed in (now zoom out first, then deselect, then re-check home after 0.8 s), `read_resources` failed when the gems row was unreadable (now by row position, gems optional), "Upgrade time" anchor included the changing value. User: **Builder Base is out of scope for now.**

- 2026-12-19: **first real attack done** (all troops by hold-deploy, heroes+siege by tap): 59% / 1 star, net gain about +0.5M gold, +1.27M elixir, +8k dark incl. bonus. `vision/armybar.py` (slots, empty), `modules/attack.deploy`, states battle_mp / battle_result_mp / rate_dialog. Findings: swipe pans the map, hold deploys ~6 units/s; xN badge OCR unreliable (deploy until the card is grey); multiplayer battle shows Surrender, not End Battle; Edit Army counters do not show trained stock.

- 2026-12-19: **unattended attack loop verified live** (`modules.attack.attack_once`): home -> Find a Match -> scout (loot >= 600k gold+elixir else Next, max 3) -> deploy 10 troop cards by hold + siege + 4 heroes by tap -> result -> Return Home -> Rate dialog Later. Run 2: +1.31M gold, +1.89M elixir, +9.9k dark. Shortcuts: fixed left-edge deploy point, no spells, no hero abilities, flat loot threshold.

- 2026-12-19: **Edit Army mapped** (current army only): tap troop card -> edit mode (red minus per card, unit drawer); minus removes one unit, tapping a drawer card adds one; applies instantly. Snack pack reward screens classified and closed. Not yet built: unit-name icon library + `modules/army.py` (set target composition). The Edit Army counters never drop after an attack (auto refill), but the Clan Castle units do.

- 2026-12-19: **review fixes** (reviewer agent on b50b786..90c88cd): upgrade now checks the dialog title (name) and the pay-button currency and reads the list only when it stopped scrolling; Next/leave taps are screen-guarded (`nav.go(src=battle_scout)`); hero slots snap to their own grid (+ 4th-hero fallback); second anchor for battle_result_mp; commented-out CLOSE entries restored; wait_result accepts the snack screens. Open from the review: AdbDevice has no pinch (fallback path only), deploy may spill into the next card if the game auto-selects it (check live), `upgrade.start` guards have no scripted test, `fight()` assumes siege < 1330 <= heroes and spells >= 1840.

- 2026-12-19: **battle speed** (user): one tap on the 1x button = 4x, tap once only (verified; ~25 s faster per battle). **Farm runs**: 6 real attacks so far, each +0.6M to +1.6M gold and +0.4M to +2.1M elixir (Battle Bake 2x + league bonus). Reward popups after attacks (Star Bonus, Snack Packs, Android rate dialog) are all handled by `nav.settle_home`. Resource OCR joins split fragments.

## Done (control panel + unattended recovery, 2026-12-19 / 20)
- `dist/GOBLIN.app` (`python -m tools.make_app`) opens the panel (`ui/`, 127.0.0.1:8765) as its own window: goal, army command, loot filter, storages to
  fill, spend level, reserve, clan-castle request, collect, hero/spell/siege/reward options, breaks and active hours, live view (30.2 fps, second
  video-only scrcpy session), statistics, log, custom dropdowns. One settings file (`state/settings.json`), re-read every cycle.
- Walls hardened: verified filter, per-row target level (cap `wall_max_level` 20), buttons found by their labels (the selection bar changes shape),
  confirm dialog checked and cancelled on any mismatch, one wall level per resource per round, walls left shown in the panel.
  Live: 7 walls for 21M elixir, 3 walls for 9M gold.
- Survives the emulator: `device/emulator.py` starts BlueStacks and the game; capture raises `DeviceLost` and reconnects; the farm retries every
  failed cycle with waits of 5 s to 15 min (reconnect, then game restart) and stops only after 6 problems in a row; a stranded search or battle is
  finished; a failed wall round is retried 3 attacks later. Live: farm started with BlueStacks closed, then attacked unaided.

## Done (gem safety, 2026-12-20, two reviewer passes)
- A wall confirm with 0 free builders opened a 216-GEM offer (nothing was spent). Now: builder counter first; `builders_busy` state closed by X only;
  a wall pay button is tapped only with a WHITE price (red = not affordable = gem offer), the exact total read off that button and enough resources;
  Okay/Cancel only on a dialog that reads "Upgrade Walls" (army: "Remove ..."); the empty-grass picker needs grass colour AND grain (it had chosen
  the green gem button); filter buttons only with the popup open (the same spots are the gems "+" and Shop cards); list swipes close any dialog they open.
  Dry run on the live game (payment disabled, 2026-12-20): 6 walls for gold and 8 for elixir passed every check. The resource reading does NOT work with
  the build panel open (bars move): the pay guard uses the home reading. Not yet seen live: the real pay + confirm through these checks (builders busy).

## Done (army editor, 2026-12-19)
- `modules/army.py` `set_army(dev, troops, spells, siege)`: trash block + confirm, open drawer, scroll, tap icon cards (templates from `tools/unit_library`, 65 units named via info dialogs). Live: 11 Electro Dragon + 11 Minion = 352/352, 5 Rage + 1 Freeze = 11/11. CLI: `python -m tools.army "troops: electro dragon x11, minion x11; spells: rage x5, freeze; siege: stone slammer x1"`. Saved Recipes never used. Spec is stored in `state/army.json` (git-ignored) so the attack can name bar cards.
- `vision/armybar.layout` classifies the (centred) bar: troop / siege / hero / spell / cc_spell, using card detection, count text, CC shield badges. `attack.fight` = troops by hold, siege + heroes by tap, hero ability (2nd tap) after 3 s, Rage along a line, Freeze centre. First live dragon attack: +840k gold, +1.23M elixir, +11k dark (4x speed on).

## Done (farm loop + walls, 2026-12-19)
- `modules/farm.py` + `python -m tools.farm --goal walls|fill|"upgrade:<name>,walls" [--attacks N --hours H]`: attack -> request troops -> spend on goals; relaunches the game if it vanished (`nav.ensure_game`), stops after 3 failures in a row, logs `logs/farm.jsonl` (loot, delta, per-hour). Mid-battle 'Pick a Reward!' is picked automatically (Dark Elixir > Elixir > Gold).
- `modules/walls.py`: bulk wall upgrade via the build panel (filter Gold + Cost Min, select 'Wall x N' row, Upgrade More, +10/+1, confirm). Live: 2 walls L19->20 for 20M gold, 7 walls L13->14 for 14M elixir. Every step read back (count, button cost, dialog text, resource drop).
- 2-attack test of the loop: 2/2 ok, ~1.5M gold + 1.5M elixir per attack with Battle Bake.

## Decisions
- 2026-12-19: **Never use or depend on Saved Recipes** (user). The army is always built by editing the CURRENT army (Edit Army, My Army tab). The Saved Recipes tab is read-only knowledge; do not tap Use/Edit/Share there.
- 2026-12-18 (user): **scope = PERMANENT game features only.** Anything tied to a temporary event (Craft/Raid/Winter events, event items like the lollipop/cupcake snacks, event cards, event currencies, seasonal skins) is NOT built for; at most the bot must survive it (unknown popup -> stop/close). Existing event-related states (`events`, `season_calendar`, `magic_snacks`) are only close-handlers.
- 2026-12-18 (user): the BlueStacks window stays FULLSCREEN from now on (after an automatic relaunch it opens small: the bot cannot press Fn+F without macOS Accessibility permission). Verified it changes nothing for the bot: capture (scrcpy, Android 1920x1080), OCR, classifier, pinch and a real tap (collect_all cleared 3 dark bubbles) all work in fullscreen. The bot never depends on the Mac window; only the user's own mouse clicks can interfere while it runs.
- 2026-12-18 (user): Mac mini + BlueStacks Air over ADB; Python first, Rust later where measured; scope = all ACBot features; old GOBLIN obsolete.
- 2026-12-18: frames = scrcpy H.264 stream, latest frame buffered (30 fps, 0.11 ms read) now that adb shell works; `exec:screencap` raw (185 ms) stays as fallback (`device/adb.py`).
- 2026-12-18: input = scrcpy control socket (tap/swipe/key/multi-touch); persistent `adb shell` is the fallback (all methods within ~25 ms: the game's UI response dominates).
- 2026-12-18: matching = full-res grayscale inside a tight ROI (half-res rejected: 1 px shift breaks it); OCR = Apple Vision accurate on macOS (digit templates as the cross-platform fallback).
- 2026-12-18: canonical resolution 1920x1080 (native), `device/adb.py` rejects any other size.

## Findings (measured facts that changed the plan)
- 2026-12-20: **level 20 walls are limited to 150 pieces** (350 walls at TH19; the limit came with level 20 on 2026-11-16, per the
  clash-of-clans.1337wiki.com walls page dated 2026-12-05, not checked against Supercell's notes). So the 'x 148' row for level 20 is the
  remaining allowance, not the number of L19 walls: it stays at 148 while L18 walls move up to 19. The other ~200 walls max at L19.
- 2026-12-20: a wall bought alone opens 'Upgrade Wall to Level N?' with its own Confirm button, not the 'Upgrade Walls' dialog. A digit on the
  HUD can read as a letter ('S16'); a zoomed re-read of that row gets it.
- 2026-12-20: the badge on a build-list row is the level AFTER the upgrade ("Wall (Level 19)" = the row badged 20). Vision does not report a
  lone "0" (matched by template). The filter popup dims the screen, so nothing under it classifies: check the popup's own headings.
- Walls: upgrade instantly but **need one FREE builder** (corrected 2026-12-20: with 0/6 the game answers the confirm with a 216-GEM offer, state `builders_busy`, X only; the bot now checks the counter first), cost the same in gold or elixir. Cost is per wall (L19->20 = 10M, L15 = 3M, L14 = 2M; 148 walls still at L19 = ~1.5B gold in total). The build list shows one 'Wall x N' row per level; selecting it + 'Upgrade More' lets you add walls (+1/+10) and the pay buttons show the total. Third pay button = event Rocks: never tapped.
- Build panel filter (button at (1462,33)): Resource (gold/elixir/dark), Type, Sorting Cost Max/Min; Gold + Cost Min puts walls on page 1. Active buttons have a yellow bar (G channel > 140). The list keeps gliding after a swipe: wait 1.5 s before reading rows.
- Android BACK on the bare village opens 'Confirm Exit - quit the game?' (Okay quits!): this is what dropped the game to the launcher. Now a classified state `confirm_exit` whose CLOSE is Cancel. Never send BACK at home.
- Storage size cannot be read from the HUD bars (fill is drawn from the icon side, text overlaps); estimate = largest amount ever seen (state/farm.json). 'Full' during fill mode = an attack whose gain was < 15% of the scout loot.
- Siege: the white '!' on the siege card means "not deployed yet", NOT empty; the clan castle's machine deploys fine with it (live 2026-12-19). Only the toast
  'Your <machine> is empty!' means our own machine is not built. The bot deploys whatever machine is on top, no swap.
- A 'Pick a Reward!' banner (3 cards) can appear mid-battle and covers the map; the bot picks it by the `reward_first` setting (event currency last) and waits
  for it to leave before doing anything else.
- The bar is centred and its width depends on the army, so fixed card grids do not work; use `armybar.cards`/`layout`.
- 2026-12-20: after BlueStacks is quit and reopened adb no longer lists `emulator-5554`; `adb connect 127.0.0.1:5555` works (one place: `device/emulator.py`).
  It opens as a small window on its Store page; the game still renders 1920x1080 to the capture, so the window size does not matter to the bot.
- 2026-12-20: while BlueStacks closes, the screen turns portrait; a card slice outside that frame crashed the farm in OpenCV. Non-1920x1080 frames now read
  as unknown.
- 2026-12-20: a list swipe on a still-gliding build list can register as a tap and open an upgrade dialog (nothing was confirmed): every list swipe goes through `upgrade.scroll`, which closes it.
- 2026-12-20: with a Magic Snack active the scout screen shows an 'Army Boosted' badge that pushes 'Boost Heroes' 320 px right: anchor screens only on things
  that cannot move (scout = End Battle + Next).
- 2026-12-18: **BlueStacks Air adb was an allow-list until the user turned ADB on in its settings (RESOLVED, kept for the record):** only getprop/dumpsys/logcat/screencap work; `input`, `am`, `pm`, `wm`, `ls`, `id`, `app_process`, interactive shell, push all return `error: closed`. With the setting off this killed adb input, scrcpy, uiautomator2, screenrecord. With it on, all of those are available. (`docs/research/input.md`)
- 2026-12-18: tap spots must come from a look at the frame, not a guess: (540,640) looked like empty grass but was a Guardian Shrine hit area. `device` taps are exact; the SPOT choice is the risk.
- 2026-12-18: village animation changes a 96x54 gray thumbnail by ~1.2 (mean abs diff), a selected building ~4.4, a dialog ~77: screen-change detector threshold 3.0.
- 2026-12-18: **Army selection in this UI = Saved Recipes** (named armies with Use/Edit/Share; the account has "loot bot"), reached from the pre-battle army review screen; ACBot's "army slot" tabs/crops do not apply.
- 2026-12-18: **Donating costs resources** in this version ("Donation Resource" dialog: Giant 9,000 elixir, gem tab separate): the donate module must read the cost and respect a budget, and never touch the gem tab.
- 2026-12-18: scouting screen shows "Loot Available 2x" (event doubling icons) next to the numbers: the loot reader must handle the 2x icons; Next costs 1,800 gold each; "Battle starts in: NNs" counts down.
- 2026-12-18: transitions (search -> scout, end battle -> home) can take >4 s: wait for a recognised screen, never a fixed time.
- 2026-12-18: with `control=true` the scrcpy server sends no video until BOTH sockets (video, then control) are connected.
- 2026-12-18: `adb forward` accepts the TCP connection before the device socket exists, then closes it: a scrcpy client must retry until a byte arrives (1 of 3 early runs failed without it).
- 2026-12-18: PNG encode on the device is the screencap cost: raw 184 ms vs PNG 490 ms. `shell:` (pty) is slow and CPU heavy; the `exec:` service is not.
- 2026-12-18: half-res template matching is NOT shift-tolerant (1 px shift: 0.9999 -> 0.86-0.94). Use full-res gray in a ROI. (An earlier note blaming odd template origins was wrong; the reviewer caught it.)
- 2026-12-18: cv2 and PyAV print an objc duplicate-class warning on macOS but work together fine (only avdevice camera capture would be affected). PyAV is needed again (scrcpy decode).
- 2026-12-18: Mac window capture and native clicks both need user-granted permissions (Screen Recording, Accessibility); this terminal has neither.
- 2026-12-18: the dimmed scene under the dialog still animates (10 frames = 10 distinct hashes): frame-equality is not a stall detector.

---
# Original plan (2026-12-18) — a starting hypothesis, will drift; Now/Next/Done above are authoritative

Fresh build. The old GOBLIN (tkinter + Win32 on Google Play Games, linear flow.json, templates from May 2026) is
legacy: its templates no longer match the current game UI. Nothing from it is reused except ideas.
Reference for behaviour: `reference/ACBOT-ANALYSIS.md` (what ACBot Basic/Pro do). No ACBot code or images are copied.

## Scope (user decision 2026-12-18): ALL ACBot features, no Basic/Pro tiers, everything on by default
Full list is in `reference/ACBOT-ANALYSIS.md`. Build order only (not tiers): the foundation set first because every
later feature depends on the same loop, then the rest.
- **Foundation:** Dragon + E-Dragon/Loon farming, loot filters, hero re-tap, air-troop spread, end on stars/%, walls,
  request donations, Clan Games, multi village.
- **Progress:** upgrades/research (priority lists + suggested), Rush TH, pets, hero equipment, place new buildings/walls,
  collectors, loot cart, helpers, obstacles, achievements, weekly deal, free shop gift, Season Pass, smart potions.
- **Builder Base:** battles, upgrades, research, walls, obstacles, Rush BH.
- **Clan:** donating (donate-only, speed), request & dump, accept join requests, Capital Raids, ranked/war/CWL, auto war start.
- **Attack strategies:** Electro Dragon, Dragon, Valkyrie+Quake, Valkyrie 1 side, BArch/Goblin, Super Minion+Quake,
  Super Barbarian+Quake, Squad 4 Side, Thrower Smash.
- **Accounts/running:** up to 100 villages, switch on timer / loot full / builders busy, root profile swap, account creation,
  active hours, humanized breaks, end conditions, XP farming, statistics.

## Architecture (4 layers, each testable alone)
1. **Device** (`device/`): one interface `frame() -> ndarray`, `tap(x,y)`, `swipe(...)`, `key(...)`, `zoom_out()`.
   Backend A: Android emulator over ADB (screencap + input tap). Backend B (later): Win32 window.
   Fixed 1920x1080 (native) so templates and coordinates are stable.
2. **Vision** (`vision/`): template matcher (OpenCV, single scale), digit/OCR reader for loot numbers
   (digit templates first, Tesseract only if needed), screen-state classifier from a table `state -> templates`.
3. **Engine** (`engine/`): loop = observe -> classify screen -> act. NOT a linear step list.
   Global interrupt table is checked every tick (connection lost, inactivity, maintenance, rate-us, new popups,
   "village under attack") so the bot recovers from anything unexpected. Modules plug in as tasks.
4. **Modules** (`modules/`): `farm` (search, filter, deploy, hero re-tap, end, return), `walls`, `clangames`,
   `donate_request`, `multivillage`. Each on/off per profile.
Plus: profiles (one JSON per village), logging, a small UI (sidebar pages like ACBot: General, Attack, Multi Village,
Clan, Log) added last.

## Language: Python first, Rust later
The bottleneck is capturing templates and tuning game logic, not CPU (ADB screencap ~150-300 ms dominates).
Python (opencv, adbutils, pytest) gets us running fastest. Keep the Vision and Engine APIs small and pure
so they can be ported to Rust one unit at a time with the rust-anything skill if we want a single fast exe.

## Phases (each ends with a gate; one at a time, proven before next)
| # | Phase | Gate |
|---|-------|------|
| 0 | Device layer + 1920x1080 frame capture + input (blocked, see Now) | 10 frames saved (done), a tap lands where asked (open) |
| 1 | Frame recorder + own template set for the CURRENT UI (home, attack, battle, end, popups, errors) | templates cut from real frames |
| 2 | Screen classifier + interrupt/recovery table | offline replay test: >=95% of saved frames classified right |
| 3 | Farm: Dragon/E-Dragon (search, loot OCR filter, deploy geometry, heroes, end, home) | 20 attacks in a row, no stall |
| 4 | Walls upgrader | upgrades N walls to chosen level |
| 5 | Clan Games + request donations | completes a task / sends a request |
| 6 | Multi village (timer, loot full), up to 5 profiles | rotates 3 accounts for 2 h |
| 7 | UI + stats + packaging | one-click start |
| 8 | Upgrades/research, Rush TH, pets, equipment, place new buildings, daily chores (collectors, loot cart, shop gift, ...) | upgrades queue empties on a test village |
| 9 | Remaining strategies (Valkyrie, Super Minion, Super Barb, BArch, Squad 4 Side, Thrower) + end on stars/% | each strategy wins >= its target rate |
| 10 | Builder Base (battles, upgrades, walls, Rush BH) | a full BB cycle unattended |
| 11 | Clan: donate, request & dump, join requests, Capital Raids, ranked/war/CWL | each mode completes once |
| 12 | Scale + safety: up to 100 villages, root profile swap, active hours, breaks, XP farming | 24 h run, no manual help |

## Testing approach
Record real frames while playing, store them with the expected screen name. `pytest` replays them through the
classifier and matcher, so most logic is tested without a running game or emulator.

## Decisions made (user, 2026-12-18)
- Platform for now: **Mac mini + BlueStacks Air** (Apple M4), driven over ADB. Windows/LDPlayer later, same Device interface.
- **Python first**, Rust port later where it pays off. Scope: everything ACBot has (see above).
- Old GOBLIN is obsolete (game UI changed): fresh build, new templates.

## Phase 0 findings (live check, read-only)
- BlueStacks Air running; `adb devices` -> `emulator-5554` (model SM_G998B), Android 13, arm64-v8a, adb 37.0.3 at /opt/homebrew/bin/adb.
- Clash of Clans (`com.supercell.clashofclans`) is the focused app. Screen is **1920x1080** natively.
  Canonical resolution for our templates = 1920x1080 (we own the templates; no need to copy ACBot's 1600x900).
- `adb exec-out screencap -p` works: ~0.7 s/frame via a new process each time. Too slow for a loop: use a persistent adb
  connection (adbutils) or raw screencap, target < 300 ms. `adb shell wm size/density` fails with "error: closed" on
  BlueStacks, so resolution is set in BlueStacks settings, not by adb.
- First real interrupt case captured: "Anyone there? You have been disconnected due to inactivity" -> RELOAD GAME button.
  Goes straight into the interrupt/recovery table.
- Need to confirm in BlueStacks settings: ADB enabled (already works), resolution 1920x1080, single instance.
