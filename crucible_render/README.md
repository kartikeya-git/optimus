# crucible_render

Preview renders of the Vanguard scenes with the [Crucible](https://github.com/codepawl/crucible) engine
(`@codepawlhq/crucible`, a WebGL2 renderer driven from headless Chromium). It replaces the Blender scripts in
`vanguard_v2/render/` for quick looks; those still work if you have Blender.

It reads the same input as the Blender scripts: a folder with `scene.json` and one binary STL per part, as written by
`vanguard_v2/cad/scene.py`. No conversion step.

## Setup
    cd crucible_render && npm install          # Node 20.19+; needs Chrome or Chromium
    export CHROME_PATH=/path/to/chrome         # default: /opt/pw-browsers/chromium
    npm run smoke                              # writes smoke.png (a cube)

Without a GPU it falls back to software GL (SwiftShader): about 7 s for the 944-piece robot at 800x1000.

## Use
    node render.mjs <scene_dir> <out_dir> [--views front,side,back,three_quarter] [--size 1200x900]
                    [--palette ref|user] [--only REGEX] [--skip REGEX] [--ground] [--fov 28] [--prefix NAME]
Views are presets (`front side back left top three_quarter rear34 front34_left hero`) or `name:azimuth:elevation`
(azimuth 0 = seen from the front, 90 = from the +X side). `--only` / `--skip` filter parts by name, e.g.
`--only '^(foot|ankle)_'`.

    ../vanguard_v2/bricks: python br_export.py ../../inputs/rcj ../../inputs/bodyf <out>
    ./render_blocks.sh <out> <png_dir>         # trailer, armoured, convoy, exploded, block maps
    python ../tools/sheet.py sheet.png 3 600 <png_dir>/trailer/*.png

CAD frame (x right, y toward the tail, z up, mm) is turned to Crucible's y-up and scaled by 0.01 in `page.js`; the floor
of the model sits at 0. Smooth normals are used across edges under 40 degrees, so cylinders look round and chamfers stay sharp.
