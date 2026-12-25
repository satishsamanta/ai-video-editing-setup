# Generate character reference sheets in parallel with Codex (prompts in script/chars.json).
param([string[]]$Only = @())
$proj = Split-Path $PSScriptRoot -Parent
$codex = (Get-AppxPackage OpenAI.Codex).InstallLocation + "\app\resources\codex.exe"
$spec = Get-Content "$proj\script\chars.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$dir = "$proj\images\chars"
New-Item -ItemType Directory -Force $dir | Out-Null
$ids = $spec.chars.PSObject.Properties.Name
if ($Only.Count) { $ids = $ids | Where-Object { $Only -contains $_ } }
$ids = $ids | Where-Object { -not (Test-Path "$dir\$_.png") }
"To generate: $($ids -join ', ')"
$jobs = foreach ($k in $ids) {
  $prompt = "Use your image generation tool to create ONE image and save it as $k.png in the current folder (landscape 1536x1024). If the tool lets you pass reference images, pass the attached image as a STYLE reference only. $($spec.style) $($spec.chars.$k)"
  Start-Job -Name $k -ArgumentList $codex, $dir, $prompt, "$proj\$($spec.ref)" -ScriptBlock {
    param($codex, $dir, $prompt, $ref)
    "" | & $codex exec --skip-git-repo-check --sandbox workspace-write -C $dir -i $ref -- $prompt 2>&1 | Select-Object -Last 1
  }
}
$jobs | Wait-Job | Out-Null
foreach ($j in $jobs) { "$($j.Name): " + ((Receive-Job $j) -join ' ') }
Get-ChildItem $dir | Select Name, Length
