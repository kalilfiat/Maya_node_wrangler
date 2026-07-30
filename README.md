![Maya PBR Wrangler](./assets/image/MayaPBRWranglerThumbnail.png)

# Maya PBR Wrangler

A lightweight PBR material setup tool for Autodesk Maya, inspired by Blender's
Node Wrangler workflow.

Select one or more meshes, click once, choose every texture in the set, and the
tool builds and assigns an Arnold `aiStandardSurface` network automatically.
It can also update an existing Arnold material without rebuilding it.

## Highlights

- One-click material creation and assignment
- Live selection and material feedback
- Automatic texture detection from common naming conventions
- Correct `sRGB` and `Raw` color-space assignment
- Base Color + Ambient Occlusion multiplication
- Automatic Gloss-to-Roughness inversion
- Normal, Bump, and Displacement utility networks
- Clear in-viewport success feedback
- One Undo step for the entire setup operation
- Automatic material names based on the selected mesh

## Supported maps

| Map | Common filename tokens | Color space |
| --- | --- | --- |
| Base Color | `basecolor`, `albedo`, `diffuse`, `color` | sRGB |
| Ambient Occlusion | `ao`, `ambient`, `occlusion` | Raw |
| Roughness | `roughness`, `rough`, `rgh` | Raw |
| Gloss | `gloss`, `glossiness` | Raw |
| Metallic | `metallic`, `metalness`, `metal` | Raw |
| Specular | `specular`, `spec` | Raw |
| Normal | `normal`, `nrm`, `norm` | Raw |
| Bump | `bump`, `bmp` | Raw |
| Displacement | `displacement`, `disp`, `height` | Raw |
| Transmission | `transmission`, `transparency` | Raw |
| Emission | `emission`, `emissive`, `emit` | sRGB |
| Alpha | `alpha`, `opacity` | Raw |
| Subsurface Color | `subsurface`, `sss` | sRGB |

Filename tokens can be separated with underscores, dots, hyphens, or `#`.
CamelCase names such as `RockBaseColor_4K.png` are supported as well.

## Installation

1. Copy `maya_pbr_wrangler.py` into:

   ```text
   Documents/maya/<version>/plug-ins
   ```

2. In Maya, open **Windows > Settings/Preferences > Plug-in Manager**.
3. Find and load `maya_pbr_wrangler.py`.
4. Enable **Auto load** if you want the tool available on every Maya launch.

The window opens automatically when the plugin loads.

## Usage

### Create a new material

1. Select one or more mesh objects.
2. Click **CREATE MATERIAL + CONNECT TEXTURES**.
3. Select all texture files belonging to the PBR set.
4. Click **Connect textures**.

The tool creates an `aiStandardSurface`, builds the detected map network, and
assigns it to every selected mesh.

### Update an existing material

1. Select a mesh with an `aiStandardSurface` or `standardSurface`.
2. Click **UPDATE EXISTING MATERIAL**.
3. Select the new texture files.

Only detected inputs are updated. Maps that were not selected remain unchanged.

## Example texture set

```text
wood_basecolor.png
wood_roughness.png
wood_metallic.png
wood_normal.png
wood_height.exr
wood_ao.png
```

## Requirements

- Autodesk Maya 2022 or newer
- Arnold for Maya (`mtoa`)

## Development

The filename detection tests run without a Maya installation:

```powershell
python -m unittest discover -s tests -v
```

## Scope

Maya PBR Wrangler is designed for fast shader setup and iteration. It is a
focused surfacing utility, not a replacement for a full look-development
pipeline.
