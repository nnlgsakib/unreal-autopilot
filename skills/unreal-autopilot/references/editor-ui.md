# Drive the editor window like a person

`SlateInspectorToolset.SlateInspectorToolset` reads every button, field and tab of the Unreal window and presses them. Use it for what has no tool or Python API: import panels, wizards, project settings pages, the console box, dialogs that ask a question. It works on Unreal's own windows only, not on Windows file pickers or other programs.

`ue.py ui` wraps it:

| Command | Does |
|---|---|
| `ui windows` | Lists Unreal's windows (main window, dialogs, floating tabs) |
| `ui find TEXT [ROOT_REF]` | Widgets whose line contains TEXT, each with the panel it sits in. Copy the `[ref=...]` |
| `ui find TEXT --source` | The same, plus the C++ file and line that built each widget: the way into the engine code behind any button |
| `ui click REF` | `--double`, `--button right` |
| `ui type REF "text" --submit` | Types into a text box; `--submit` presses Enter |
| `ui key Ctrl+S` | A key on the focused widget: `Enter`, `Escape`, `Tab`, `SpaceBar`, `Delete`, `Ctrl+A` |
| `ui select REF "Option"` | Picks an item in a drop-down by its text |
| `ui hover REF`, `ui drag FROM TO` | Tooltips; drag and drop (Content Browser to viewport, reorder lists) |
| `ui shot [REF] --out a.png` | Picture of the active window or one widget. Look at it before and after a click |
| `ui wait TEXT [--gone]` | Waits until a text appears or disappears, for example a progress dialog |

Raw tool names, for `call_tool` or sandbox scripts: `Windows`, `Snapshot` (`ref`, `maxDepth`, `bIncludeSourceLocations`), `Click`, `Type`, `PressKey`, `SelectOption`, `FillForm` (many fields at once), `Hover`, `Drag`, `Screenshot`, `WaitFor`, `Observe`, `Unobserve`.

## How to work

1. `ui shot` to see the window. `ui find` with words you see on screen to get references.
2. Panels you will use for a while: `Observe` their ref, so new widgets get references at once. `Unobserve` after.
3. One action, then `ui shot` or `ui find` again. Dialogs, menus and new tabs change the tree, and old references can die.
4. Open things with the menu like a person: `ui find "Window"`, click it, `ui find "Movie Render Queue"`, click.
5. Text boxes in property panels commit on Enter or when focus leaves: use `--submit`, or `ui key Tab`.

## Known behaviour

- References like `b12` and `tb4` are new after every editor restart and when a panel rebuilds.
- A click often only focuses a button or tab: the editor toolbar (Play, Stop), Landscape mode and others. If nothing happened, follow it with `ui key SpaceBar` (tested: Play starts, Stop stops). Check the result with `find` or `shot`, do not trust the `true` that click returns.
- Toolbar buttons with only an icon (Settings, Platforms, add actor) have no text. Find them by position in a `shot`, or by a neighbour with text, or use the menu bar instead.
- `find`, `shot` and `wait` read the front window. Dialogs and tool windows like Message Log become the front window: `ui windows`, then `ui windows select N` or `ui windows close N`.
- Do not write to editor-mode settings objects under `/Engine/Transient` while their panel is open. That crashed the editor. Type into the panel instead.
- A modal dialog (a question with OK or Cancel, "create layer info", "save changes") blocks every other MCP call until it is answered. `ui windows` shows it. Answer it with `ui click`, or tell the user exactly which button to press.
- A long action, such as a landscape import, can make the call time out while it keeps working. `ui wait` or watch the log, and never press twice.
- The console box at the bottom takes console commands and, in Python mode, Python. `ue.py bridge` finds it by itself.
- The viewport stops drawing while Unreal is in the background. `ue.py front` first, when pictures do not change.
- Native Windows dialogs (file open, crash reporter, installer) are not Slate. Ask the user to click, or avoid them: most importers take a path in a text box or a Python call.

## When to use what

| Goal | Best way |
|---|---|
| Change a property of an asset or actor | `ObjectTools.set_properties`, not clicks |
| Run a menu command that has a console command | `ue.py console` |
| Something only a panel can do | This guide |
| Find out which engine code a button runs | `ui find "Button text" --source`, then read that file (see `stack.md`) |
