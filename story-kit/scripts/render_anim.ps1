# Render the puppet animation in parallel frame ranges, then join with the audio mix (NO subtitles in this video).
# -Out: final file (default renders\final_anim.mp4). Parts are equal frame ranges, cut at a shot start near each split.
param([int]$Parts = 3, [int]$Conc = 3, [string]$Out = "")
$proj = Split-Path $PSScriptRoot -Parent
$anim = "$proj\anim"
if (-not $Out) { $Out = "$proj\renders\final_anim.mp4" }
$data = Get-Content "$anim\src\data.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$total = $data.duration
$starts = @($data.shots | ForEach-Object { $_.f0 })
$cuts = @(0)
for ($i = 1; $i -lt $Parts; $i++) {
  $target = [math]::Round($total * $i / $Parts)
  $cuts += ($starts | Sort-Object { [math]::Abs($_ - $target) } | Select-Object -First 1)
}
$cuts += $total
$cuts = $cuts | Sort-Object -Unique
$jobs = @()
for ($i = 0; $i -lt $cuts.Count - 1; $i++) {
  $a = $cuts[$i]; $b = $cuts[$i + 1] - 1
  $part = "$proj\renders\anim_part$i.mp4"
  "part $i : frames $a-$b"
  $jobs += Start-Job -ArgumentList $anim, $a, $b, $part, $Conc -ScriptBlock {
    param($anim, $a, $b, $out, $conc)
    Set-Location $anim
    npx remotion render src/index.ts Story $out "--frames=$a-$b" "--concurrency=$conc" --muted --crf=16 2>&1 | Select-Object -Last 2
  }
}
$jobs | Wait-Job | Receive-Job
$list = "$proj\renders\anim_concat.txt"
(0..($cuts.Count - 2) | ForEach-Object { "file '" + ("$proj\renders\anim_part$_.mp4" -replace '\\', '/') + "'" }) | Set-Content $list -Encoding ascii
# footsteps (scripts/add_steps.py) sit on top of the voice/music mix when that file exists
$mixwav = if (Test-Path "$proj\renders\mix_steps.wav") { "$proj\renders\mix_steps.wav" } else { "$proj\renders\mix.wav" }
# Intel Quick Sync when it works on this computer, otherwise x264
ffmpeg -v quiet -f lavfi -i testsrc2=s=640x360:d=1 -c:v h264_qsv -f null -
$venc = if ($LASTEXITCODE -eq 0) { @('-c:v', 'h264_qsv', '-global_quality', '20', '-preset', 'slow') } else { @('-c:v', 'libx264', '-crf', '18', '-preset', 'medium') }
ffmpeg -v error -y -f concat -safe 0 -i $list -i $mixwav -filter_complex "[0:v]scale=in_range=pc:out_range=tv,format=yuv420p[v]" -map "[v]" -map 1:a @venc -g 50 -c:a aac -b:a 192k -shortest -movflags +faststart $Out
ffprobe -v error -show_entries format=duration -of csv=p=0 $Out
