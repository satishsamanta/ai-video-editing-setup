# Preview for approval before the full render: frame grid (one frame per shot) + a short reel of the parts that changed.
# -Name sets the output folder/file; -Clips (needed) is "shot:from:to,..." in frames relative to the shot start.
param(
  [string]$Name = "preview",
  [Parameter(Mandatory)][string]$Clips
)
$proj = Split-Path $PSScriptRoot -Parent
$anim = "$proj\anim"
$out = "$proj\renders\$Name"
New-Item -ItemType Directory -Force $out | Out-Null
$data = Get-Content "$anim\src\data.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$byKey = @{}; foreach ($shot in $data.shots) { $byKey[$shot.key] = $shot }
Set-Location $anim
if (-not (Test-Path "$out\grid")) { npx remotion render src/index.ts Preview "$out\grid" --sequence --image-format=jpeg --concurrency=6 2>&1 | Select-Object -Last 1 }
$mixwav = if (Test-Path "$proj\renders\mix_steps.wav") { "$proj\renders\mix_steps.wav" } else { "$proj\renders\mix.wav" }
$list = @()
$i = 0
foreach ($c in ($Clips -split ",")) {
  $k, $from, $to = $c -split ":"
  $a = $byKey[$k].f0 + [int]$from; $b = [math]::Min($byKey[$k].f0 + [int]$to, $byKey[$k].f1 - 1)
  $raw = "$out\raw_$i.mp4"; $fin = "$out\clip_$i.mp4"
  npx remotion render src/index.ts Story $raw "--frames=$a-$b" --concurrency=6 --muted --crf=16 2>&1 | Select-Object -Last 1
  $t0 = $a / 25; $dur = ($b - $a + 1) / 25
  Push-Location "$proj\edit"
  ffmpeg -v error -y -i $raw -ss $t0 -t $dur -i $mixwav -filter_complex "[0:v]setpts=PTS+$t0/TB,scale=in_range=pc:out_range=tv,format=yuv420p,setpts=PTS-STARTPTS,format=yuv420p[v]" -map "[v]" -map 1:a -c:v libx264 -crf 18 -preset fast -c:a aac -b:a 160k -shortest $fin
  Pop-Location
  $list += "file '" + ($fin -replace '\\', '/') + "'"
  $i++
}
$list | Set-Content "$out\list.txt" -Encoding ascii
ffmpeg -v error -y -f concat -safe 0 -i "$out\list.txt" -c copy -movflags +faststart "$out\${Name}_reel.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$out\${Name}_reel.mp4"
