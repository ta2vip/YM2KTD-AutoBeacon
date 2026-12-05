$ErrorActionPreference = 'Stop'
$dir = 'C:\Beacon'
New-Item -ItemType Directory -Force $dir | Out-Null
$tmp = "$dir\beacon.tmp"
try {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://ta2vip.github.io/YM2KTD-AutoBeacon/beacon.wav' -OutFile $tmp -TimeoutSec 20
    $b = [IO.File]::ReadAllBytes($tmp)
    if ($b.Length -lt 1024 -or [Text.Encoding]::ASCII.GetString($b,0,4) -ne 'RIFF' -or [Text.Encoding]::ASCII.GetString($b,8,4) -ne 'WAVE') { throw 'Invalid WAV' }
    Move-Item -Force $tmp "$dir\beacon.wav"
} finally { Remove-Item $tmp -ErrorAction SilentlyContinue }
