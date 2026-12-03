# LibreSprite Mindustry

A customized Windows build of [LibreSprite](https://github.com/LibreSprite/LibreSprite) with native tools for Mindustry sprite workflows.

## Tools

### Radial4 (R4)

The **R4** button in the symmetry toolbar combines horizontal and vertical mirroring with 90-degree rotated reflections. The canvas shows guides and a draggable center. R4 is independent of 3D Paint, so both modes can be used together.

### 3D Paint

Paint over existing shades with another material's three-tone palette. 3D Paint reads the color *already under the brush* and paints the corresponding tone from the chosen material set.

| Existing pixel | Selected red set produces |
|---|---|
| Gray shadow \`#494D67\` | Red shadow \`#780F21\` |
| Gray midtone \`#75758A\` | Red midtone \`#B42222\` |
| Gray highlight \`#A6A6A8\` | Red highlight \`#D56650\` |
| Unrecognized or transparent pixel | Red midtone \`#B42222\` |

Use the **3D Paint** checkbox in the drawing context bar to turn the mode on or off. Select a destination material from the adjacent dropdown and click **Sets...** to open the palette editor.

The palette editor lets you:
- create or delete sets (up to 32), or edit the name and three main colors
- add any number of shadow, midtone, and highlight **aliases** as comma-separated \`#RRGGBB\` values
- keep the palette sets between sessions using LibreSprite preferences

The current implementation is restricted to **RGB sprites** and exact six-digit RGB matches. It produces opaque paint colors and treats unknown pixels as the target midtone. Indexed and grayscale sprites use LibreSprite's original painting behavior.

Normal erasing and non-paint effects remain unchanged. Existing pixel colors map by their registered tone even when they belong to a different material set.

## Windows downloads

See [Releases](https://github.com/Ulrich-AM/libresprite-mindustry/releases). Extract the portable ZIP to a fresh folder and run \`Radial4-Windows/libresprite.exe\`. Do not mix DLL files with an older installation.

## Reproducible build

The GitHub Actions workflow in \`.github/workflows/radial4_windows.yml\` downloads the pinned upstream LibreSprite revision, applies \`apply_patch.py\` (Radial4), then \`apply_paint3d.py\` (3D Paint), compiles on Windows UCRT64, verifies the SDL3 runtime, and publishes a Windows artifact.

Local builds are available through \`build_windows_ucrt64.sh\` in MSYS2 UCRT64 on Windows.

## Technical notes

- The patch is kept separate from upstream source for easier upgrades.
- Source color matching uses a single palette database per stroke.
- Tone matching prefers the first registered set when a color is assigned to more than one tone.
- Pixel edits go through LibreSprite's existing tool-loop, selection mask and undo mechanisms.
- The same palette database is tested independently with C++ unit tests.
- An automated build/startup check does not replace a manual in-editor drawing test.

LibreSprite is GPL-2.0 licensed. Redistributed builds and source changes must retain its licensing obligations.
