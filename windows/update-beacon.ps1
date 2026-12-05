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
try {
    $ok = $false
    for ($i=0; $i -lt 3; $i++) {
        try {
            $nonce = [Guid]::NewGuid().ToString("N")
            Invoke-WebRequest -UseBasicParsing -Uri "$base/beacon.wav?v=$nonce" -OutFile $tmp -TimeoutSec 15 -Headers @{'Cache-Control'='no-cache'}
            $b = [IO.File]::ReadAllBytes($tmp)
            if ($b.Length -lt 44 -or [Text.Encoding]::ASCII.GetString($b,0,4) -ne 'RIFF' -or [Text.Encoding]::ASCII.GetString($b,8,4) -ne 'WAVE') { throw 'Invalid WAV' }
            if ([BitConverter]::ToUInt32($b,4) + 8 -ne $b.Length) { throw 'Incomplete WAV' }
            Replace-Wav
            Write-Output "WAV updated: $($b.Length) bytes"
            $ok=$true; break
        } catch { $msg = "$(Get-Date -Format s) attempt $i : $($_.Exception.Message)"; Write-Warning $msg; if ($i -lt 2) { Start-Sleep -Seconds 3 } }
    }
    if (!$ok) {
        throw "Bulletin update failed; see C:\Beacon\update.log"
    }
} finally { Remove-Item $tmp -ErrorAction SilentlyContinue }
