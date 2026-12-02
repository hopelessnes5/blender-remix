<p align="center"><b>English</b> · <a href="docs/README.ru.md">Русский</a></p>

<h1 align="center">Remix Toolkit for Blender</h1>

<p align="center"><em>Open RTX Remix captures in Blender. Build replacements and export them into your mod.</em></p>

<p align="center">
  <a href="https://github.com/hopelessnes5/blender-remix/releases/latest"><img src="https://img.shields.io/github/v/release/hopelessnes5/blender-remix?label=version" alt="Latest version"></a>
  <a href="https://github.com/hopelessnes5/blender-remix/commits/dev/"><img src="https://img.shields.io/github/last-commit/hopelessnes5/blender-remix/dev?label=last%20commit" alt="Last commit on dev"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Wine-64748b" alt="Windows and Wine">
  <img src="https://img.shields.io/badge/format-OpenUSD-3fb950" alt="OpenUSD">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/PARITY.md">Feature parity</a> ·
  <a href="docs/PLUGIN_PIPELINE.ru.md">Pipeline</a> ·
  <a href="https://github.com/hopelessnes5/blender-remix/issues">Issues</a>
</p>

## The 30-second version

Import a capture, edit meshes, materials or lights in Blender, and export replacements into a target sublayer of your Remix mod. The add-on runs in Blender using its bundled OpenUSD bindings. It requires no separate RTX Remix Toolkit, Omniverse Kit or background service.

| What you want to do | Where to do it |
| --- | --- |
| Inspect a capture | Import it from the RTX Remix sidebar |
| Replace meshes or lights | **Export Selected Meshes/Lights** |
| Replace a material | **Export Selected Materials** |
| Hide or restore a captured mesh | **Hide Selected Meshes** / **Restore Hidden Meshes** |
| Preview existing mod changes in Blender | **Apply Mod File Changes** (experimental) |

## Quick start

### Install

Requires Blender 4.0+ on Windows (or Wine on Linux). The release zip bundles `texconv`.

1. Download the [latest release](https://github.com/hopelessnes5/blender-remix/releases).
2. In Blender: `Edit > Preferences > Add-ons > Install...` and pick `rtx_remix_importer.zip`.
3. Enable **Remix Toolkit for Blender**.

For a source install, put `texconv.exe` into `rtx_remix_importer/texconv/` and install the `rtx_remix_importer` folder. If Blender ignores code changes, delete the `__pycache__` folders and restart.

### Export your first replacement

1. Open the **RTX Remix** panel in the 3D Viewport sidebar (`N`) and import a capture.
2. Set the mod file (`mod.usda`) and choose the target sublayer.
3. Place replacements and press `Export Selected Meshes/Lights` or `Export Selected Materials`.
4. Use `Hide Selected Meshes` / `Restore Hidden Meshes` to mask captured geometry without exporting it.

`Export Settings` controls scale, material inheritance, normal encoding and output folders. `Hide Target Mesh` and `Auto Apply Transforms` are hidden in the UI (behavior follows export rules). Capture list scanning runs once on scene load; `Exported Assets` and `Asset Processing` are merged into a collapsible **Legacy** panel. See [REMIX_RUNTIME_LIGHTS.ru.md](docs/REMIX_RUNTIME_LIGHTS.ru.md) for mesh-light and shaping runtime notes. Every write goes to the active target layer.

## RTXIO texture packages

After exporting the mod, open **Project → Pack RTXIO Textures** and choose a
split size if needed. The operator uses the RTXIO packager from the add-on's
`rtxio_bin` folder and writes `mod.pkg` and any fragments beside the active USD
mod file. It preserves the USD layers and loose DDS files.

## Limits

- Skinned meshes and non-USD sources (FBX/OBJ/glTF) are not supported.
- `Apply Mod File Changes` is experimental.
- A mesh with several materials is exported as separate USD meshes.

## Credits

Based on the original *Remix Toolkit for Blender* by sambow23; maintained by [hopelessnes5](https://github.com/hopelessnes5/). Ported NVIDIA code keeps its Apache-2.0 attribution headers.

This project uses AI-generated code. It is independent of NVIDIA. RTX Remix, the RTX Remix Toolkit and AperturePBR materials belong to NVIDIA.
