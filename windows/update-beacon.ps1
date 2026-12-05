$ErrorActionPreference = 'Stop'
$dir = 'C:\Beacon'
New-Item -ItemType Directory -Force $dir | Out-Null
$base = 'https://raw.githubusercontent.com/ta2vip/YM2KTD-AutoBeacon/beacon-live'
$tmp = "$dir\beacon.tmp"
$dest = "$dir\beacon.wav"
function Silence {
    $m = New-Object IO.MemoryStream
    $w = New-Object IO.BinaryWriter($m)
    $w.Write([Text.Encoding]::ASCII.GetBytes('RIFF')); $w.Write([int]1060)
    $w.Write([Text.Encoding]::ASCII.GetBytes('WAVEfmt ')); $w.Write([int]16)
    $w.Write([int16]1); $w.Write([int16]1); $w.Write([int]8000); $w.Write([int]8000)
    $w.Write([int16]1); $w.Write([int16]8)
    $w.Write([Text.Encoding]::ASCII.GetBytes('data')); $w.Write([int]1024)
    $b = New-Object byte[] 1024
    for ($i=0; $i -lt 1024; $i++) { $b[$i]=128 }
    $w.Write($b); $w.Flush()
    [IO.File]::WriteAllBytes($tmp,$m.ToArray()); $w.Dispose()
    Replace-Wav
}
function Replace-Wav {
    if ([IO.File]::Exists($dest)) { [IO.File]::Replace($tmp,$dest,"$dir\beacon.previous.wav") }
    else { [IO.File]::Move($tmp,$dest) }
}
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$now = [DateTimeOffset]::UtcNow
$tr = $now.ToOffset([TimeSpan]::FromHours(3))
$night = ($tr.TimeOfDay.TotalMinutes -ge 1410 -or $tr.TimeOfDay.TotalMinutes -lt 480)
try {
    $ok = $false
    for ($i=0; $i -lt 3; $i++) {
        try {
            $nonce = [Guid]::NewGuid().ToString("N")
            $s = Invoke-RestMethod -Uri "$base/status.json?v=$nonce" -TimeoutSec 12 -Headers @{'Cache-Control'='no-cache'}
            $age = ($now - [DateTimeOffset]::Parse($s.generated_at)).TotalMinutes
            if ($age -gt 40 -or $age -lt -2) { throw 'Stale bulletin' }
            if ($night -and $s.mode -ne 'earthquake') { Silence; $ok=$true; break }
            if (!$night -and $s.mode -eq 'quiet') { throw 'Night bulletin expired' }
            Invoke-WebRequest -UseBasicParsing -Uri "$base/beacon.wav?v=$nonce" -OutFile $tmp -TimeoutSec 15 -Headers @{'Cache-Control'='no-cache'}
            if ((Get-FileHash $tmp -Algorithm SHA256).Hash -ne $s.sha256) { throw 'Hash mismatch' }
            Replace-Wav
            $ok=$true; break
        } catch { $msg = "$(Get-Date -Format s) attempt $i : $($_.Exception.Message)"; Add-Content "$dir\update.log" $msg; Write-Warning $msg; if ($i -lt 2) { Start-Sleep -Seconds 3 } }
    }
    if (!$ok) {
        if ($night -or !(Test-Path $dest) -or ((Get-Date) - (Get-Item $dest).LastWriteTime).TotalMinutes -gt 40) { Silence }
        throw "Bulletin update failed; see C:\Beacon\update.log"
    }
} finally { Remove-Item $tmp -ErrorAction SilentlyContinue }
