# Dig through the whole stack

When a tool, setting or render does something odd, find the reason in the code or the data instead of guessing. Most engine source ships with every Unreal install.

## Where things are

`python ue.py engine` prints the folders.

| Question | Look in |
|---|---|
| What an MCP tool really does, its exact inputs | `<engine>/Plugins/Experimental/Toolsets/<Toolset>/`: Python tools in `Content/Python/`, C++ tools in `Source/` (functions marked `AICallable`) |
| How an engine feature works | `<engine>/Source/Runtime`, `Source/Editor`, `Source/Developer` |
| A plugin (Movie Render Queue, Water, PCG, Niagara) | `<engine>/Plugins/**/Source` |
| Which code a button in the editor runs | `ue.py ui find "Button text" --source`: file and line |
| Python API of a class | Bridge: `help(unreal.ClassName)`, `dir(unreal.ClassName)`; the C++ header lists the `UFUNCTION`s |
| What a console variable does | `EditorAppToolset.SearchCVars`; the C++ source has its full help text: `grep -rn '"r.Lumen.Something"' <engine>/Source` |
| Default settings | `<engine>/Config/Base*.ini`, then the project's `Config/Default*.ini`, then `Saved/Config` |
| How the New Project window, importers or the build work | `Source/Editor/GameProjectGeneration`, `Source/Editor/UnrealEd`, `Source/Programs/UnrealBuildTool` |

Search with ripgrep or grep, narrow to one folder, and read whole functions, not single lines.

## When something breaks

1. **Log.** `ue.py log "Error|Warning|Fatal|Ensure" -n 60`. Find the first error, not the last. `LogsToolset.SetVerbosity` makes one category say more.
2. **Crash.** `Saved/Crashes/<newest>/`: `CrashContext.runtime-xml` has the error and call stack, the log is next to it. `UnknownFunction` in a call stack means the editor symbols are not installed (Epic launcher: engine Options, "Editor symbols for debugging"), but the module names still show where it happened.
3. **Read the message literally.** `Ran out of memory allocating 33177600 bytes` is 3840 x 2160 x 4: one 4K picture. `Array index out of bounds: 0 into an array of size 0` right after `PIE Ended while Movie Pipeline was still active` means the render was stopped during warm-up.
4. **Find the message in the source.** `grep -rn "Job has a primary preset specified" <engine>/Plugins` lands on the line that logs it; the code around it explains what happened. Here: a queued job with a preset is reset to the saved preset when the render starts, so job changes must use `set_configuration`.
5. **Measure the machine.** Windows: free and committed memory (`Get-CimInstance Win32_OperatingSystem`), the editor's commit size, graphics memory (`nvidia-smi`), the System event log (event 2004 "low virtual memory" names the process). A number that climbs by the same amount per frame is something kept per frame.
6. **Profile inside Unreal.** Console: `stat unit`, `stat gpu`, `profilegpu`, `memreport -full` (writes to `Saved/Profiling`), `obj list class=StaticMesh`. For deeper timing: `trace.start default,gpu,memory`, reproduce, `trace.stop`, and open the `.utrace` in Unreal Insights.
7. **Prove it.** Change one thing, measure again, keep the change only if the number moved. Write the finding into the project notes with the evidence (log line, source file).

## Rules

- Engine and plugin source is for reading. Do not edit the installed engine. Fix things in the project: settings, a project C++ class, a script, a material copy.
- A crash call stack or log can contain user paths and names. Do not paste it into public issues without asking.
