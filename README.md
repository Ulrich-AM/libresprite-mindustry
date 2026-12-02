# LibreSprite Mindustry: Radial4

A lightweight native LibreSprite customization for drawing four-quadrant pixel art with horizontal and vertical mirroring plus 90-degree rotated reflections.

The source patch adds an **R4** button to the symmetry toolbar, live stroke duplication, canvas guide lines, and a movable symmetry center. It produces up to eight unique copies of a stroke within four canvas quadrants.

## Build

A GitHub Actions Windows build will download a pinned upstream LibreSprite source revision, apply `apply_patch.py`, compile a modified LibreSprite executable, and upload a downloadable Windows ZIP to the workflow's **Artifacts** area.

This repository contains a patch and build tooling, not the entire upstream LibreSprite source tree. Upstream: https://github.com/LibreSprite/LibreSprite

Until an Actions build completes successfully, the patch and workflow should be treated as unverified against the full application.

## Use

In the modified editor, choose **R4** on the symmetry toolbar. Drawing then uses horizontal/vertical mirrors combined with 90-degree rotations, with visible center guides. For precise four-quadrant rotational symmetry, a square canvas is recommended.

## License

LibreSprite is licensed under GPL-2.0. Changes to the program must comply with the upstream license. See https://github.com/LibreSprite/LibreSprite/blob/master/LICENSE.txt .
