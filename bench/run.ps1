# Aufruf: pwsh bench\run.ps1  -> Zeit je Benchmark mit albus.py (Mittel aus 3 Läufen)
$root = Split-Path $PSScriptRoot
foreach ($f in Get-ChildItem "$PSScriptRoot\*.alb") {
    $t = 1..3 | ForEach-Object { (Measure-Command { $out = python "$root\albus.py" $f.FullName 2>&1 }).TotalSeconds }
    "{0,-12} {1,7:N2} s   Ausgabe: {2}" -f $f.BaseName, ($t | Measure-Object -Average).Average, ($out | Select-Object -First 1)
}
