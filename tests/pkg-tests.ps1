# Tests für pkg.py (der Paketmanager). Usage: pwsh tests\pkg-tests.ps1   Exit code 1 bei einem roten Fall.
# Jeder Fall läuft in einem frischen Temp-Ordner mit eigener Registry (ALBUS_REGISTRY), die echte Registry bleibt unberührt.
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$pkg = Join-Path $root "pkg.py"
$work = Join-Path ([IO.Path]::GetTempPath()) ("albus-pkg-" + [guid]::NewGuid().ToString("N"))
$reg = Join-Path $work "registry"; $proj = Join-Path $work "project"
New-Item -ItemType Directory $reg, $proj | Out-Null
$env:ALBUS_REGISTRY = $reg
$env:PYTHONIOENCODING = "utf-8"
$pass = 0; $fail = 0

function Publish($name, $version, $deps = @{}, $code = "init text x") {
    $d = Join-Path $reg "$name\$version"
    New-Item -ItemType Directory $d -Force | Out-Null
    @{ name = $name; version = $version; main = "main.alb"; dependencies = $deps } | ConvertTo-Json | Set-Content (Join-Path $d "albus.json") -Encoding utf8
    Set-Content (Join-Path $d "main.alb") $code -Encoding utf8
}
function Pkg { $o = & python $pkg @args 2>&1; [pscustomobject]@{ Code = $LASTEXITCODE; Out = ($o -join "`n") } }
function Check($name, [bool]$ok, $detail = "") {
    if ($ok) { $script:pass++; Write-Host "ok    pkg_$name" -ForegroundColor Green }
    else { $script:fail++; Write-Host "FAIL  pkg_$name  $detail" -ForegroundColor Red }
}

Publish base 1.0.0; Publish base 1.2.0; Publish base 2.0.0
Publish app 1.0.0 @{ base = "^1.0.0" }
Publish loopa 1.0.0 @{ loopb = "*" }; Publish loopb 1.0.0 @{ loopa = "*" }
Set-Location $proj
try {
    $r = Pkg add base; Check "add_needs_init" ($r.Code -ne 0 -and $r.Out -match "albus init")
    $r = Pkg init; Check "init" ($r.Code -eq 0 -and (Test-Path albus.json))
    $r = Pkg init; Check "init_twice_refused" ($r.Code -ne 0)
    $r = Pkg add base@^1.0.0; Check "caret_picks_newest_1x" ($r.Code -eq 0 -and $r.Out -match "base 1.2.0")
    $r = Pkg add base@2.0.0; Check "conflict_is_reported" ($r.Code -ne 0 -and $r.Out -match "Konflikt")
    $r = Pkg add "base@~1.0.0"; Check "tilde_conflicts_with_other_minor" ($r.Code -ne 0 -and $r.Out -match "Konflikt")
    Remove-Item albus.json, albus.lock, albus_packages -Recurse -Force; Pkg init | Out-Null
    $r = Pkg add "base@~1.0.0"; Check "tilde_stays_in_minor" ($r.Code -eq 0 -and $r.Out -match "base 1.0.0")
    Remove-Item albus.json, albus.lock, albus_packages -Recurse -Force; Pkg init | Out-Null
    $r = Pkg add app; Check "dependencies_come_along" ($r.Code -eq 0 -and (Test-Path albus_packages\base\main.alb) -and (Test-Path albus_packages\app\main.alb))
    $lock = Get-Content albus.lock -Raw | ConvertFrom-Json
    Check "lock_has_hashes" ($lock.base.version -eq "1.2.0" -and $lock.base.sha256.Length -eq 64)
    $r = Pkg list; Check "list_marks_dependency" ($r.Out -match "base 1.2.0\s+\(Abh")
    $r = Pkg verify; Check "verify_ok" ($r.Code -eq 0)
    Add-Content albus_packages\base\main.alb "tampered"
    $r = Pkg verify; Check "verify_detects_change" ($r.Code -ne 0 -and $r.Out -match "base")
    $r = Pkg update; Check "update_restores" ($r.Code -eq 0 -and (Pkg verify).Code -eq 0)
    $r = Pkg remove app; Check "remove_cleans_orphans" ($r.Code -eq 0 -and -not (Test-Path albus_packages\base) -and -not (Test-Path albus_packages\app))
    $r = Pkg add nothere; Check "unknown_package" ($r.Code -ne 0 -and $r.Out -match "gibt es in der Registry nicht")
    $r = Pkg add "..\x"; Check "bad_name_refused" ($r.Code -ne 0 -and $r.Out -match "kein Paketname")
    $r = Pkg add base@9.9.9; Check "no_matching_version" ($r.Code -ne 0 -and $r.Out -match "keine Version")
    $r = Pkg add loopa; Check "cycle_is_reported" ($r.Code -ne 0 -and $r.Out -match "Kreis")
    $r = Pkg search ba; Check "search" ($r.Out -match "base 2.0.0")
    # pack: ein Paketordner wird veröffentlicht, dieselbe Version nie zweimal
    $mine = Join-Path $work "mine"; New-Item -ItemType Directory $mine | Out-Null; Set-Location $mine
    @{ name = "mine"; version = "0.1.0"; main = "main.alb" } | ConvertTo-Json | Set-Content albus.json -Encoding utf8
    Set-Content main.alb "init text m" -Encoding utf8
    $r = Pkg pack; Check "pack" ($r.Code -eq 0 -and (Test-Path (Join-Path $reg "mine\0.1.0\main.alb")))
    $r = Pkg pack; Check "pack_same_version_refused" ($r.Code -ne 0 -and $r.Out -match "gibt es schon")
}
finally { Set-Location $root; Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue }
Write-Host "`n$pass passed, $fail failed (pkg)"
if ($fail) { exit 1 }
