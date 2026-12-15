# Colour grading and stylized looks

Work like a colourist: measure, change one thing, measure again. Eyes adapt and screens differ, numbers do not.

## Tools

- `look/grade.py`: puts a look on the whole view through its own Post Process Volume, `AutopilotGrade`. It sits above the level's own volumes with a higher priority. It never edits the level's volumes, and `{"off": true}` (or deleting that actor) brings the old look back.
- `film/pictures.py scopes A.png [REF.png]`: brightness spread, crushed and clipped share, saturation, and the colour cast in shadows, mid-tones and highlights. Given a reference, it also prints the difference.
- `film/pictures.py sheet`: before and after side by side.

```
python ue.py py look/grade.py '{"look": "looks"}'                       # list the looks
python ue.py py look/grade.py '{"look": "teal_orange", "strength": 0.7}'
python ue.py py look/grade.py '{"look": "film", "set": {"white_temp": 7000, "vignette_intensity": 0.5}}'
python ue.py py look/grade.py '{"look": "neutral", "stylize": {"posterize": 6, "outline": 1}}'
python ue.py py look/grade.py '{"off": true}'
```

Looks: `neutral`, `film`, `warm_golden`, `cold`, `teal_orange`, `bleach_bypass`, `noir`, `vintage`, `dreamy`, `pastel`, `vivid`, `cyberpunk`, and stylized `toon`, `anime`, `pixel_art`, `painting`.
`set` takes any Post Process setting by its Python name. Colour settings are `[r, g, b, all]`, where the 4th number scales all three channels: `color_saturation`, `color_contrast`, `color_gamma`, `color_gain`, `color_offset`, each also with `_shadows`, `_midtones`, `_highlights`. Others include `white_temp`, `white_tint`, `film_slope`, `film_toe`, `film_shoulder`, `film_black_clip`, `film_white_clip`, `bloom_intensity`, `vignette_intensity`, `film_grain_intensity`, `scene_fringe_intensity`, `color_grading_lut`, `auto_exposure_bias`.

Stylize passes (post-process materials, made once in `/Game/Autopilot/Looks`):

| Pass | Value | Look |
|---|---|---|
| `posterize` | number of brightness bands, 4 to 8 | Flat cel-shaded colour, hue kept |
| `outline` | line width in pixels, 1 to 2 | Ink lines where depth jumps (silhouettes, steps) |
| `pixelate` | pixel size, 4 to 10 | Retro pixel art. Pair with `posterize` 6 to 10 |
| `painterly` | brush radius, 3 to 6 | Kuwahara filter: oil-paint patches. Radius 6 and up is slow in 4K |

## Order of work

1. **Exposure first.** Get the subject's mid-tones right before any colour. A grade cannot fix a picture that is too dark.
2. **Measure the neutral picture**: `grade.py {"off": true}`, take a shot, run `scopes`. Check clipping (more than about 1% clipped in sky or lamps is fine; on faces or the subject it is not) and crushed blacks.
3. **Balance.** Remove casts you did not intend: shadows and mid-tones near 0 warm/cool, unless the scene's light is meant to be coloured.
4. **Look.** Apply a look at `strength` 0.5 to 0.8, then adjust with `set`. Full strength is usually too much on real scenes.
5. **Compare** with the reference by numbers (`scopes picture.png reference.png`), and by eye on a sheet. Fix the biggest difference first: brightness, then warm/cool by range, then saturation.
6. **Check in motion and in the final render.** Grain, bloom and painterly passes can flicker or crawl. Stylize passes cost GPU time: check the frame rate and the render speed.

## Facts measured in the editor

- `white_temp` above 6500 **warms** the picture, below 6500 cools it. Measured with the scopes: 7600 moved mid-tones by +17 warm and highlights by +43, 5200 by -21 and -34. Many people expect the reverse.
- A post-process material that reads the screen must go through the engine's helpers: `GetDefaultSceneTextureUV(Parameters, PPI_PostProcessInput0)`, offsets in `GetSceneTextureBufferSize(...).zw`, and `ClampSceneTextureUV`. Raw screen positions read the wrong part of the buffer and produced a scrambled picture.
- Python `WeightedBlendable(1.0, material)` with positional arguments left the material empty. Set `weight` and `object` by name.
- A newly made post-process material shows nothing until its shader has compiled. Wait a few seconds before judging a picture.
- An asset that was deleted in this editor session cannot be made again under the same name: `create_asset` returns nothing. `grade.py` puts a version in its asset names for this reason.
- Region colour casts change with the scene content: one brightly coloured object can move "highlights" a lot. Compare the same frame only.

## Per shot and in films

- One look for a whole film: the volume is enough.
- Different looks per shot: put the settings on each shot's Cine Camera (`post_process_settings`, blend weight 1) instead of a volume, or key the volume's settings in Sequencer.
- Final finishing is usually done in an editing program. If the user grades in DaVinci Resolve, keep Unreal's grade mild and render PNG (or EXR for more room). Do not bake in strong looks they may want to change.
- For a matched look between Unreal and an editing program, export a LUT from it and set `color_grading_lut` (a 256 x 16 strip texture, sRGB off, no mipmaps, compression `ColorLookupTable`).
