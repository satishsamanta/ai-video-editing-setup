# Generate rig poses (characters for cutout animation), empty background plates and props with Codex.
param([int]$Throttle = 6, [string[]]$Only = @())
$proj = Split-Path $PSScriptRoot -Parent
$codex = (Get-AppxPackage OpenAI.Codex).InstallLocation + "\app\resources\codex.exe"
$spec = Get-Content "$proj\script\rig_assets.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$out = "$proj\anim\src_images"
New-Item -ItemType Directory -Force $out | Out-Null
$ids = $spec.items.PSObject.Properties.Name
if ($Only.Count) { $ids = $ids | Where-Object { $Only -contains $_ } }
$ids = $ids | Where-Object { -not (Test-Path "$out\$_.png") }
"To generate: $($ids -join ', ')"
$jobs = @()
foreach ($id in $ids) {
  while (@($jobs | Where-Object State -eq 'Running').Count -ge $Throttle) { Start-Sleep -Seconds 3 }
  $it = $spec.items.$id
  $imgArgs = @()
  foreach ($r in @($it.refs)) { if ($r) { $imgArgs += @("-i", "$proj\$r") } }
  $style = $spec.styles.($it.style)
  if ($it.pose) { $style = $style.Replace("{pose}", $it.pose) }
  if ($it.expr) { $style = $style.Replace("{expr}", $it.expr) }
  $prompt = "Use your image generation tool to create ONE image and save it as $id.png in the current folder. If the tool lets you pass reference images, pass the attached images as references. $style $($it.prompt)"
  $jobs += Start-Job -Name $id -ArgumentList $codex, $out, $prompt, $imgArgs -ScriptBlock {
    param($codex, $dir, $prompt, $imgArgs)
    "" | & $codex exec --skip-git-repo-check --sandbox workspace-write -C $dir @imgArgs -- $prompt 2>&1 | Select-Object -Last 1
  }
}
$jobs | Wait-Job | Out-Null
foreach ($j in $jobs) { "$($j.Name): " + ((Receive-Job $j) -join ' ') }
Get-ChildItem $out -Filter *.png | Select Name, Length
