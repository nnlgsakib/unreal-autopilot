# Roadmap

23 of 37 done.

Ticked only by tests: `python tests/roadmap.py` (offline) and `python tests/roadmap.py --live PROJECT` (in a throwaway Unreal project). To tick a box, add its test (see the top of `tests/roadmap.py`), not an x.

## Done so far

- [x] Offline checks of ue.py, bridge, sandbox scripts and recipes. all checks passed (2026-12-18)
- [x] Retarget animations between skeletons (`character/retarget.py`). skeleton recognised: True, animations made: 2 of 2, unmatched chains: 0 (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Costume parts follow the body (`character/dress.py`). part follows body: True, hand gap 0.00 cm (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Characters acting in film shots (`ANIMATIONS` in `build_reel.py`). animation sections in the shot: Tutorial_Walk_Fwd, Tutorial_Idle (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Stylize passes compile and attach: toon, painting, pixel art (`look/grade.py`). toon, painting, pixel art; problems: none (live, Unreal 5.8.4, Windows, 2026-12-15)

## 1. Finish what exists

- [ ] No editor crash when a render starts with the bridge on (Python crashed twice at render start). Test written, not run live yet
- [x] Every colour look moves the picture the way its name says (measured with scopes). 11 looks measured; wrong: none (live, Unreal 5.8.4, Windows, 2026-12-15)
- [ ] Chaos Cloth on a costume part, live (5.8: the pin weight map is painted by hand). No test yet
- [ ] Groom hair and fur bound to a character, live (needs a groom asset: none ships with the engine). No test yet
- [ ] MetaHuman created and animated, live (needs Epic sign-in for rigging and the optional MetaHuman content). No test yet
- [ ] Switchable outfits with Mutable, live (needs a Customizable Object made in the editor: Python cannot build its graph). No test yet
- [ ] Motion Matching locomotion, live (5.8: the anim graph node is placed by hand). No test yet
- [ ] Stylized looks checked in a moving render (flicker, speed). No test yet
- [ ] Works on macOS. No test yet
- [ ] Works on Linux. No test yet
- [ ] Works on the next Unreal version after 5.8. No test yet

## 2. Game development

- [x] Gameplay basics: Enhanced Input, Game Mode, Player Controller, movement, cameras, save games. player BP_PlayerCharacter_C; W held 2 s moved it 691 cm; mouse turned it 136 deg; save game ok (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Menus and HUD (UMG). HUD on screen True, SetScore(7) shows 'Score: 7.0', SetHealth(0.25) bar 0.25; menu on screen True, cursor True, no body True, Quit button ends the game True (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Enemies and NPCs: AI controller that chases the player along the navigation mesh. placed 1513 cm from the player; in Play 252 cm, 4 s later 168 cm (nav volume added by the test) (live, Unreal 5.8.4, Windows, 2026-12-15)
- [ ] Behavior Tree and StateTree editing (5.8: the editor rebuilds trees from its graph; StateTree tasks and compile are editor-only). No test yet
- [x] Abilities (Gameplay Ability System): effect, ability, granted to a character. player got the ability at BeginPlay; activated True; Health 100.0 then 90.0 (effect: -10) (live, Unreal 5.8.4, Windows, 2026-12-16)
- [x] Game sound: MetaSounds, 3D sound, music. after 4 s in Play: looping MetaSound playing True, one-shot (0.3 s) stopped True, 3D falloff on the loop True (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Destruction: meshes fractured into pieces that break in Play. cube fractured into 12 parts (12 asked); in Play whole at first True, broken after Crumble True (live, Unreal 5.8.4, Windows, 2026-12-16)
- [x] Vehicles (Chaos Vehicles plugin). car holding W for 4 s: top speed 6.3 m/s (23 km/h), moved 14.0 m (live, Unreal 5.8.4, Windows, 2026-12-16)
- [x] Multiplayer: replication, testing with several players. listen server and client: 2 and 2 players; server moved its player 5 m, client sees it 0 cm from there; play settings restored True (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Big open worlds: World Partition levels and Data Layers (HLOD build not tested). partitioned level: 2 Data Layers, 5 actor files (one per actor); editor shows ['Cone', 'Cube', 'Sphere'], Play shows ['Cube', 'Sphere'] (Night layer off) (live, Unreal 5.8.4, Windows, 2026-12-16)
- [x] Performance: Unreal Insights, GPU profiling, Nanite and Lumen budgets. capped at 30 FPS, measured 30.0 FPS over 186 frames (median 33.3 ms, p99 36.63 ms) (live, Unreal 5.8.4, Windows, 2026-12-15)

## 3. Shipping a game

- [ ] Packaged playable build (Windows first, then Android and consoles). Test written, not run live yet
- [x] Automation and Functional Tests, run on every change. hidden editor ran the level's tests: {'Bad': 'Fail', 'Good': 'Success'} (live, Unreal 5.8.4, Windows, 2026-12-15)
- [x] Source control for Unreal: Git LFS or Perforce, file locking. git: .umap goes to LFS and is lockable: True; Saved and Intermediate ignored, Content kept: True (2026-12-18)
- [ ] Mobile, VR (OpenXR), localisation. No test yet

## 4. The plugin itself

- [x] Specialist agents: level designer, gameplay programmer, technical artist, QA tester. agents: art-director, colorist, gameplay-programmer, level-designer, qa-tester, technical-artist; broken: none (2026-12-18)
- [x] Slash commands for common jobs: status, picture of the view, safe save. commands: unreal-plan, unreal-save, unreal-shot, unreal-status; broken: none (2026-12-18)
- [ ] Every live test passed in the last live run. **Failing:** 16 of 18 live tests pass; still open: packaging, render-crash (2026-12-18)
- [x] Main skill routes each request to an area skill and agent; plan tasks name theirs. 9 skills (unreal-autopilot, unreal-characters, unreal-color, unreal-environment, unreal-film, unreal-fix, unreal-gameplay, unreal-scene, unreal-vfx), 6 agents, 20 task kinds routed; broken: none (2026-12-18)
- [x] Scene plan: creative direction, breakdown by source, small tasks ticked only with proof. plan check, next, proof required, order kept, blocked tasks skipped: pass; broken: none (2026-12-18)
- [x] CHANGELOG.md and an install section in the README. CHANGELOG.md found, install section found (2026-12-18)
