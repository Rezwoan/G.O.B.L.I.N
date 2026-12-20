# Templates
Our own, cut from real frames at 1920x1080 with `vision.match.cut(frame, box, path)`.
Never copy third-party images. Provenance of each file: add a line here.

- `errors/inactivity_title.png`: "Anyone there?" title of the inactivity dialog, box (505,422,775,476), from `tests/frames/inactivity_dialog__20261218-203637-202.png`. RELOAD GAME button centre (607,642).

## templates/screens/ (screen classifier anchors, vision/screens.py)
Cut from `captures/nav_NNNN_*.png` (live frames, git-ignored) with `vision.match.cut`; box = (x0,y0,x1,y1) in 1920x1080. Static UI chrome only. `builder_base_home` reuses `home_build.png` (same art).
- `screens/home_battle.png`: nav_0001, box (30, 868, 224, 1062)
- `screens/home_build.png`: nav_0001, box (1698, 868, 1890, 1060)
- `screens/battle_menu_multiplayer.png`: nav_0002, box (118, 70, 330, 106)
- `screens/battle_menu_single_player.png`: nav_0002, box (487, 70, 726, 106)
- `screens/battle_menu_practice.png`: nav_0002, box (908, 70, 1062, 106)
- `screens/army_review_close_x.png`: nav_0015, box (1822, 62, 1888, 130)
- `screens/army_review_my_army.png`: nav_0015, box (300, 90, 475, 125)
- `screens/army_review_cookbook.png`: nav_0015, box (1415, 90, 1585, 125)
- `screens/searching_title.png`: nav_0020, box (630, 565, 1290, 620)
- `screens/searching_return_home.png`: nav_0020, box (30, 860, 225, 1050)
- `screens/battle_scout_next.png`: nav_0021, box (1610, 745, 1860, 870)
- `screens/battle_scout_end_battle.png`: same crop as battle_end_battle (the Boost Heroes anchor moved when an "Army Boosted" badge was shown)
- `screens/battle_end_battle.png`: nav_0009, box (30, 808, 245, 880)
- `screens/battle_overall_damage.png`: nav_0009, box (1630, 790, 1850, 830)
- `screens/end_battle_dialog_title.png`: nav_0010, box (740, 290, 1160, 370)
- `screens/end_battle_dialog_cancel.png`: nav_0010, box (570, 625, 930, 760)
- `screens/end_battle_dialog_okay.png`: nav_0010, box (980, 625, 1340, 760)
- `screens/battle_result_return_home.png`: nav_0011, box (850, 750, 1100, 860)
- `screens/battle_result_total_damage.png`: nav_0011, box (891, 138, 1035, 162)
- `screens/build_menu_close_x.png`: nav_0025, box (1860, 8, 1914, 64)
- `screens/build_menu_layout_hand.png`: nav_0025, box (1270, 815, 1350, 900)
- `screens/profile_close_x.png`: nav_0030, box (1635, 45, 1715, 125)
- `screens/profile_inbox.png`: nav_0030, box (1190, 60, 1370, 115)
- `screens/chat_request_bar.png`: nav_0034, box (360, 980, 720, 1065)
- `screens/chat_collapse_arrow.png`: nav_0034, box (735, 425, 840, 555)
- `screens/donate_dialog_title.png`: nav_0035, box (780, 40, 1210, 95)
- `screens/donate_dialog_donated_strip.png`: nav_0035, box (775, 810, 1060, 850)
- `screens/war_map_war_details.png`: nav_0037, box (1695, 870, 1896, 1050)
- `screens/war_map_home_arrow.png`: nav_0037, box (1710, 465, 1845, 615)
- `screens/builder_base_home_battle.png`: nav_0039, box (30, 868, 224, 1062)
- `screens/bb_start_attack_title.png`: nav_0040, box (780, 174, 1185, 240)
- `screens/bb_start_attack_find_now.png`: nav_0040, box (1236, 645, 1620, 780)
- `screens/shop_tabs.png`: nav_0044, box (480, 36, 1000, 165)
- `screens/shop_close_x.png`: nav_0044, box (1800, 30, 1890, 115)
- `screens/events_title.png`: nav_0050, box (864, 51, 1056, 99)
- `screens/events_close_x.png`: nav_0050, box (1540, 40, 1620, 115)
- `screens/magic_snacks_card_top.png`: nav_0046, box (1090, 705, 1290, 745)
- `screens/magic_snacks_arrow.png`: nav_0046, box (1425, 900, 1470, 925)
- `screens/magic_items_tab_items.png`: nav_0048, box (600, 120, 800, 155)
- `screens/magic_items_tab_emotes.png`: nav_0048, box (1130, 120, 1300, 155)
- `screens/magic_items_close_x.png`: nav_0048, box (1790, 100, 1850, 165)
- templates/home/bubble_gold.png, bubble_elixir.png, bubble_dark.png: collect bubbles (icon only, no bubble border), cut from captures/nav_0056_closed_chat.png boxes (1138,646,1170,674), (1186,660,1216,692), (1216,581,1250,612). Zoomed-out camera scale only.
- `screens/profile_more_settings_delete_row.png`: nav_0031, box (405,255,665,305) (the DANGER page: Delete Account / Change Name); `profile_settings_tab.png`: nav_0030, box (1410,42,1628,142) (selected Settings tab); `profile_my_clan_tab.png`: nav_0032, box (455,42,672,142) (selected My Clan tab, page has Leave clan); `army_attack_button.png`: nav_0019, box (1520,925,1880,1000) (green Attack! on the pre-attack review).
- `screens/magic_snacks_info_1.png`, `magic_snacks_info_2.png`: nav_0046, boxes (1236,708,1277,747) and (1468,708,1512,747) (the "i" buttons; replace the old arrow anchor, which scored 0.87 on a second capture because of the village behind it).
- `screens/building_selected_info.png`: nav_0064 (Town Hall selected), box (508,788,582,915): the Info button of the undimmed building action bar; matched anywhere in roi (100,700,1800,1000) because the bar is centred.
- `screens/season_calendar_tabs.png` (nav_0065 box (548,705,1373,780): News | Creators | Esports) and `season_calendar_close_x.png` (box (1770,30,1870,100)): the full-screen Season Calendar opened by the 2nd icon of the event tray.
- `screens/request_dialog_title|cancel|send.png`: nav_0055 boxes (600,90,1320,142), (577,675,915,818), (1005,675,1343,818). `screens/war_card_title.png`, `war_card_go.png`: nav_0066 boxes (1027,483,1253,528), (1024,702,1260,773) (the Clan War popup over the chat; clan names are NOT in these boxes).
- `screens/upgrade_dialog_time.png` (bl_tapped.png = Spring Trap upgrade dialog, box (1535,893,1710,935): the "Upgrade time" label only (the value 1H/12H changes)) and `upgrade_dialog_close_x.png` (box (1668,40,1740,125)).
- `screens/battle_result_mp_return_home.png`: nav_0095 (multiplayer result), box (837, 877, 1086, 985)
- `screens/battle_mp_surrender.png`: nav_0094 (multiplayer battle after the first deploy), box (27, 810, 247, 877); `battle_mp_overall_damage.png` = copy of battle_overall_damage
- `screens/rate_dialog_title.png` / `rate_dialog_later.png`: the Android "Rate Clash of Clans" popup, boxes (513,425,863,478) and (513,620,600,662)
- `screens/snack_pack_pancakes.png` nav_0100 (75,585,375,795), `snack_pack_bowl.png` (1627,427,1905,600); `snack_reveal_continue.png` + `snack_reveal_delivered.png` nav_0101 (780,874,1102,978) / (577,800,1302,840)
- `screens/army_edit_squads.png` nav_0108 (45,607,368,645), the drawer title (only at the unscrolled drawer); `army_edit_my_army.png` nav_0108 (300,90,475,125) (the tab is dimmed in edit mode, so it has its own cut)
- `screens/star_bonus_title.png` / `star_bonus_claim.png`: nav_0110, boxes (615,192,1305,255) and (815,795,1107,903)
- `screens/battle_result_mp_you_got.png`: nav_0095, box (915,432,1010,462) (the "You got:" label); `templates/battle/speed_1x.png`: atk_end_battle (1812,535,1872,600)
- confirm_exit_title / confirm_exit_cancel: the 'Confirm Exit - quit the game?' dialog (Android BACK on the bare village opens it; this is what dropped the game to the launcher once).
- `screens/builders_busy_title.png`: nav_0173 (the gem dialog after a wall confirm with 0 free builders), box (715, 285, 1200, 385)
