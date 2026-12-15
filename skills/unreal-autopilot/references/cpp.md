# C++

## Before the first line

- `python ue.py engine`: engine folder and version. Engine headers are in `<engine>/Source` and `<engine>/Plugins/**/Source`. Read the real header of every class you use; do not write Unreal API from memory.
- Windows needs Visual Studio 2022 with **Game development with C++**, a Windows 10/11 SDK and the **.NET Framework 4.8 SDK**. Without the last one every build stops with `Could not find NetFxSDK install dir` and `Result: Failed (RulesError)`. The fix is in the Visual Studio Installer: tick the ".NET desktop development" workload and, in its list, ".NET Framework 4.8.1 development tools". Ask the user to install it.
- A full build fails with `Unable to build while Live Coding is active` whenever **any** Unreal editor of the same engine is open, even with another project. `ue.py build` stops early in that case. Use Live Coding inside that editor, or ask the user to save and close it.
- Blueprint-only project (no `Source` folder): adding C++ changes the `.uproject`. Ask the user first. Then either make a code plugin (`PluginToolset.CreatePlugin` with a code template from `GetPluginTemplateDescriptions`), or add a game module by hand: copy the layout from `scripts/project/new_project.py --cpp` (a `Source/<Name>/` folder with `<Name>.Build.cs`, a module `.cpp`, plus `Source/<Name>.Target.cs`, `Source/<Name>Editor.Target.cs`, and a `Modules` entry in the `.uproject`).

## Write a class

Files go in `Source/<Module>/Public/` (`.h`) and `Source/<Module>/Private/` (`.cpp`); a module made from the template keeps both in `Source/<Module>/`. The header must include `<Name>.generated.h` last, and exported classes carry `<MODULE>_API`.

```cpp
// Public/SpinningActor.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpinningActor.generated.h"

UCLASS()
class MYGAME_API ASpinningActor : public AActor
{
	GENERATED_BODY()
public:
	ASpinningActor();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spin")
	float DegreesPerSecond = 45.f;

	UFUNCTION(BlueprintCallable, Category = "Spin")
	void Reverse() { DegreesPerSecond = -DegreesPerSecond; }
};
```

```cpp
// Private/SpinningActor.cpp
#include "SpinningActor.h"

ASpinningActor::ASpinningActor()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ASpinningActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AddActorLocalRotation(FRotator(0.f, DegreesPerSecond * DeltaSeconds, 0.f));
}
```

A new dependency (for example `"Niagara"`, `"UMG"`, `"EnhancedInput"`) goes into `PublicDependencyModuleNames` in `<Module>.Build.cs`. Unresolved external symbol errors almost always mean a missing module here.

## Compile

| Change | How |
|---|---|
| Code inside function bodies, editor open | Live Coding: `ue.py call LiveCodingToolset.LiveCodingToolset CompileLiveCoding`. It waits and returns compiler errors. Needs the `LiveCodingToolset` plugin (not part of All Toolsets) and Live Coding on in Editor Preferences |
| A brand-new class (new files) | Live Coding works in 5.8: tested with `ASpinningActor` above, compiled in 10 s, placed with `SceneTools.add_to_scene_from_class` (`/Script/<Module>.SpinningActor`) and it turned in Play. It warns that packaging may fail if assets reference the new type, so do a full build before packaging |
| Changed layout of an existing class (added or removed `UPROPERTY`, changed parent), new module or dependency | Save everything, ask the user to close the editor, `python ue.py build`, then open the editor again. Live Coding cannot safely change existing class layouts |
| Editor will not open after a change ("modules are missing or built with a different engine version") | `python ue.py build`, read the first error |

`ue.py build` refuses while the editor has the project open. It prints the full build output; fix the **first** `error` line, then build again. The full log is in `%LOCALAPPDATA%/UnrealBuildTool/Log.txt`.

After it compiles: make a Blueprint from the class or place it (`blueprints.md`), test in Play mode, and read the log.

## Find out how the engine does something

Search the engine source (`stack.md`): `grep -rn "class ENGINE_API UCharacterMovementComponent" <engine>/Source`. Copy patterns from the engine and its plugins rather than inventing them. Templates in `<engine>/../Templates/TP_*` show complete working game code (third person, top down, vehicles).
