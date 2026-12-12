# albus test runner. Usage: pwsh tests\run-tests.ps1 [-Filter name*] [-Show] [-Python python]
# Every case in cases.ps1 runs in its own fresh temp folder (a copy of examples\ is inside),
# so programs that write files never touch the repo. Exit code 1 if a case fails.
# Setup = @{ 'sub/x.alb' = 'content' } writes helper files into that folder before the run (e.g. for use "sub/x.alb").
param(
    [string]$Filter = "*",
    [switch]$Show,
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$albus = Join-Path $root "albus.py"
$cases = & (Join-Path $PSScriptRoot "cases.ps1")

function Norm([string]$s) { ($s -replace "`r`n", "`n").TrimEnd("`n") }

function Invoke-Albus($case, $dir) {
    $psi = [System.Diagnostics.ProcessStartInfo]::new($Python)
    $psi.WorkingDirectory = $dir
    $psi.UseShellExecute = $false
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.Encoding]::UTF8
    $psi.StandardErrorEncoding = [Text.Encoding]::UTF8
    $psi.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    $psi.Environment["PYTHONIOENCODING"] = "utf-8"
    $psi.Environment["PYTHONUTF8"] = "1"
    if ($case.Env) { foreach ($k in $case.Env.Keys) { $psi.Environment[$k] = $case.Env[$k] } }
    if ($case.Seed) { $psi.Environment["ALBUS_SEED"] = "$($case.Seed)" }
    if ($case.Setup) { foreach ($name in @($case.Setup.Keys)) {
        $path = Join-Path $dir $name
        New-Item -ItemType Directory -Force (Split-Path $path -Parent) | Out-Null
        [IO.File]::WriteAllText($path, $case.Setup[$name].Replace("`r`n", "`n"), [Text.UTF8Encoding]::new($false))
    } }
    $psi.ArgumentList.Add($albus)
    if (-not $case.NoFile) {
        $file = $case.File
        if ($null -ne $case.Src) {
            $file = "case.alb"
            [IO.File]::WriteAllText((Join-Path $dir $file), $case.Src.Replace("`r`n", "`n"), [Text.UTF8Encoding]::new($false))
        }
        $psi.ArgumentList.Add($file)
    }
    $p = [System.Diagnostics.Process]::Start($psi)
    $out = $p.StandardOutput.ReadToEndAsync()
    $err = $p.StandardError.ReadToEndAsync()
    $stdin = ""
    if ($null -ne $case.Stdin) { $stdin = (@($case.Stdin) -join "`n") + "`n" }
    try { $p.StandardInput.Write($stdin); $p.StandardInput.Close() } catch { }
    $timedOut = -not $p.WaitForExit(10000)
    if ($timedOut) { $p.Kill($true); $p.WaitForExit() }
    [pscustomobject]@{
        Out = Norm $out.Result; Err = Norm $err.Result
        Code = $p.ExitCode; TimedOut = $timedOut
    }
}

function Test-Case($case, $r, $dir) {
    $fails = @()
    if ($r.TimedOut) { return @("timeout after 10 s (endless loop?)") }
    if ($case.Error) {
        if ($r.Code -eq 0) { $fails += "expected an error, but exit code was 0" }
        if ($r.Err -notmatch $case.Error) { $fails += "stderr does not match /$($case.Error)/`n      stderr: $($r.Err)" }
    }
    elseif ($r.Code -ne 0) { $fails += "exit code $($r.Code), stderr: $($r.Err)" }
    if ($case.NoTrace -and $r.Err -match "Traceback") { $fails += "stderr shows a Python traceback instead of an albus message" }
    if ($null -ne $case.Expect -and (Norm $case.Expect) -ne $r.Out) {
        $fails += "stdout differs`n      expected: $((Norm $case.Expect) -replace "`n", ' | ')`n      actual:   $($r.Out -replace "`n", ' | ')"
    }
    if ($case.Match) { foreach ($m in @($case.Match)) {
        if ($r.Out -notmatch $m) { $fails += "stdout does not match /$m/" }
    } }
    if ($case.Files) { foreach ($name in @($case.Files.Keys)) {
        $path = Join-Path $dir $name
        if (-not (Test-Path $path)) { $fails += "file '$name' was not written"; continue }
        $got = ([IO.File]::ReadAllText($path) -replace "`r`n", "`n")
        if ($got -ne $case.Files[$name]) { $fails += "file '$name' differs: expected [$($case.Files[$name])] got [$got]" }
    } }
    return $fails
}

# Packages = @('ui'): copies the newest registry version (and its dependencies) into albus_packages of the case folder
function Install-RegistryPackage([string]$name, [string]$dir) {
    $target = Join-Path $dir "albus_packages\$name"
    if (Test-Path $target) { return }
    $best = Get-ChildItem (Join-Path $root "registry\$name") -Directory | Sort-Object { [version]$_.Name } | Select-Object -Last 1
    Copy-Item $best.FullName $target -Recurse
    $deps = (Get-Content (Join-Path $target "albus.json") -Raw | ConvertFrom-Json).dependencies
    if ($deps) { foreach ($d in $deps.PSObject.Properties.Name) { Install-RegistryPackage $d $dir } }
}

$pass = 0; $fail = 0; $todo = 0; $fixed = 0
$used = @{}
foreach ($c in $cases) {
    if ($c.File) { $used[$c.File.Replace("\", "/")] = $true }
    if ($c.Name -notlike $Filter) { continue }
    $dir = Join-Path ([IO.Path]::GetTempPath()) ("albus-test-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory $dir | Out-Null
    Copy-Item (Join-Path $root "examples") (Join-Path $dir "examples") -Recurse
    if ($c.Packages) { foreach ($n in @($c.Packages)) { Install-RegistryPackage $n $dir } }
    try {
        $r = Invoke-Albus $c $dir
        $fails = @(Test-Case $c $r $dir)
        if ($Show) { Write-Host "--- $($c.Name) (exit $($r.Code))`n$($r.Out)`n[stderr] $($r.Err)" -ForegroundColor DarkGray }
    }
    finally { Remove-Item $dir -Recurse -Force -ErrorAction SilentlyContinue }
    if ($c.Todo) {
        if ($fails.Count) { $todo++; Write-Host "TODO  $($c.Name)  ($($c.Todo))" -ForegroundColor Yellow }
        else { $fixed++; Write-Host "FIXED $($c.Name)  now passes, remove its Todo ($($c.Todo))" -ForegroundColor Cyan }
    }
    elseif ($fails.Count) {
        $fail++
        Write-Host "FAIL  $($c.Name)" -ForegroundColor Red
        $fails | ForEach-Object { Write-Host "      $_" -ForegroundColor Red }
    }
    else { $pass++; Write-Host "ok    $($c.Name)" -ForegroundColor Green }
}

# guard: every program in examples\ needs at least one case
if ($Filter -eq "*") {
    foreach ($f in Get-ChildItem (Join-Path $root "examples") -Filter *.alb) {
        if (-not $used["examples/$($f.Name)"]) { $fail++; Write-Host "FAIL  no test case for examples\$($f.Name)" -ForegroundColor Red }
    }
}

# sandbox: the JS interpreter in sandbox.html must agree with albus.py on every lesson
if ($Filter -eq "*" -and (Get-Command node -ErrorAction SilentlyContinue)) {
    & python (Join-Path $root "tools\lessons.py") | Out-Null
    $msg = & node (Join-Path $root "tools\check-sandbox.js") 2>&1
    if ($LASTEXITCODE) { $fail++; Write-Host "FAIL  sandbox lessons`n      $msg" -ForegroundColor Red }
    else { $pass++; Write-Host "ok    sandbox lessons ($msg)" -ForegroundColor Green }
}

# package manager (pkg.py) has its own runner
if ($Filter -eq "*") {
    & pwsh -NoProfile -File (Join-Path $PSScriptRoot "pkg-tests.ps1") | Where-Object { $_ -match "^(ok|FAIL)" } | ForEach-Object {
        if ($_ -match "^ok") { $pass++; Write-Host $_ -ForegroundColor Green } else { $fail++; Write-Host $_ -ForegroundColor Red }
    }
}

Write-Host "`n$pass passed, $fail failed, $todo todo (known gaps), $fixed todo now passing"
if ($fail -or $fixed) { exit 1 }
