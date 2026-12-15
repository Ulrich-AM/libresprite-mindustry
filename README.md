# LibreSprite Mindustry

A customized Windows build of [LibreSprite](https://github.com/LibreSprite/LibreSprite) with native tools for Mindustry sprite workflows.

## Tools

### Radial4 (R4)

The **R4** button in the symmetry toolbar combines horizontal and vertical mirroring with 90-degree rotated reflections. The canvas shows guides and a draggable center. R4 is independent of 3D Paint, so both modes can be used together.

### 3D Paint

Paint over existing shades with another material's palette. Each material set can have **3 to 8 shade slots**, including **6-shade palettes**. 3D Paint reads the color *already under the brush* and paints the corresponding shade from the chosen material set.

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

The current implementation is restricted to **RGB sprites** and exact six-digit RGB matches. It produces opaque paint colors and treats unknown pixels as the destination's first central shade. Indexed and grayscale sprites use LibreSprite's original painting behavior.

Normal erasing and non-paint effects remain unchanged. Existing pixel colors map by their registered tone even when they belong to a different material set.

### Gradient mode

Select the Line tool in an RGB sprite, click **Gradient...**, enable gradient mode, and apply the settings. Click and drag from the midpoint toward the edge. Choose linear, radial, seamless angular or cone lighting, exact bands or smooth interpolation, and a 3D Paint material or 2–16 custom hex colors. Drag direction sets the angular orientation; rotation adds an offset. Radial mode is light at the center by default. The default area uses the active selection if present or a circle otherwise; circle and canvas modes are also available and respect active selections. Alpha restriction preserves existing alpha. Gradient strokes ignore symmetry and take precedence over 3D Paint. Disable gradient mode for ordinary lines. Settings are session-only.

## Windows downloads

See [Releases](https://github.com/Ulrich-AM/libresprite-mindustry/releases). Extract the portable ZIP to a fresh folder and run \`Radial4-Windows/libresprite.exe\`. Do not mix DLL files with an older installation.

## Reproducible build

The GitHub Actions workflow in \`.github/workflows/radial4_windows.yml\` downloads the pinned upstream LibreSprite revision, applies \`apply_patch.py\` (Radial4), then \`apply_paint3d.py\` (3D Paint), compiles on Windows UCRT64, verifies the SDL3 runtime, and publishes a Windows artifact.

Local builds are available through \`build_windows_ucrt64.sh\` in MSYS2 UCRT64 on Windows.

## Investigating unexpected exits

This custom build includes a native palette dropdown and paint ink. A past version could destroy palette dropdown entries while its selection popup was open. This repository now caches palette data so ordinary context-bar updates do **not** recreate the dropdown widgets. The 3D Paint brush also guards source-image reads when an editing operation expands the destination canvas.

To capture a silent Windows crash, open PowerShell in the repository's `diagnostics` folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\capture_libresprite_crash.ps1
```

If LibreSprite terminates unexpectedly, check `%LOCALAPPDATA%\LibreSpriteMindustry\CrashDumps` for a .dmp file. It can be opened in WinDbg Preview or Visual Studio for a call stack. You can disable the capture by running the script again with `-Disable`.

**Privacy:** Full crash dumps can include artwork pixels, file paths, and other sensitive application memory. Do not upload them publicly.

Tests should separately cover the following combinations: normal brush without custom features, Radial4 only, 3D Paint only, both enabled, opening/closing the palette dropdown, editing palette sets, changing tools, and drawing near canvas edges.

## Technical notes

- The patch is kept separate from upstream source for easier upgrades.
- Source color matching uses a single palette database per stroke.
- Tone matching prefers the first registered set when a color is assigned to more than one tone.
- Pixel edits go through LibreSprite's existing tool-loop, selection mask and undo mechanisms.
- The same palette database is tested independently with C++ unit tests.
- An automated build/startup check does not replace a manual in-editor drawing test.

LibreSprite is GPL-2.0 licensed. Redistributed builds and source changes must retain its licensing obligations.
