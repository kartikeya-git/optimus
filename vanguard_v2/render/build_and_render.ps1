# Build the V2 blockout and render it in both palettes.  Usage: build_and_render.ps1 <out_dir>
param([Parameter(Mandatory = $true)][string]$Out)
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$py = Join-Path $root ".venv\Scripts\python.exe"
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $py -u (Join-Path $root "vanguard_v2\cad\model.py") $Out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
foreach ($pal in "ref", "user") {
    & $blender -b --factory-startup -P (Join-Path $PSScriptRoot "render.py") -- $Out $pal | Select-String "RENDER DONE|Error|Traceback"
}
& $py (Join-Path $PSScriptRoot "compare.py") $Out (Join-Path $Out "compare.png") "V2 300mm (reference colours):ref_match.png" "V2 300mm (your filament):user_match.png"
& $py -c "from PIL import Image; import sys; d=sys.argv[1]; ims=[Image.open(d+'/user_'+v+'.png').resize((700,921)) for v in ('three_quarter','side','back')]; o=Image.new('RGB',(2100,921)); [o.paste(im,(i*700,0)) for i,im in enumerate(ims)]; o.save(d+'/views.png')" $Out
