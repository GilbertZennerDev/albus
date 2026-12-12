# albus Werkzeug [vorläufig]. Aufruf: pwsh C:\Dev\coding-langs\albus\albus.ps1 <befehl> [...]
#   new NAME      neue Web-App im Ordner NAME anlegen (main.alb + ui + auth installiert)
#   run [datei]   Programm starten (Standard: main.alb)
#   pkg ...       Paketverwaltung (add, remove, list, update, verify, pack, test, search, init)
#   test          Tests der App (tests\*.alb oder main.alb)
#   docker        Dockerfile, .dockerignore und Caddy-Block für Hetzner schreiben (hochladen machst du selbst)
param([Parameter(Position = 0)][string]$Command = "help", [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest)
$ErrorActionPreference = "Stop"
$here = $PSScriptRoot
$py = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "python3" }
$env:PYTHONUTF8 = "1"

function Write-Utf8([string]$path, [string]$text) { [IO.File]::WriteAllText($path, ($text -replace "`r`n", "`n"), [Text.UTF8Encoding]::new($false)) }

switch ($Command) {
    "new" {
        if (-not $Rest) { throw "Aufruf: albus.ps1 new NAME" }
        $name = $Rest[0]
        if ($name -notmatch '^[A-Za-z0-9_-]+$') { throw "Name nur mit Buchstaben, Ziffern, _ und -" }
        $dir = Join-Path (Get-Location) $name
        if (Test-Path $dir) { throw "Den Ordner '$name' gibt es schon" }
        New-Item -ItemType Directory $dir | Out-Null
        Push-Location $dir
        try {
            & $py (Join-Path $here "pkg.py") init
            & $py (Join-Path $here "pkg.py") add ui auth i18n
            Write-Utf8 (Join-Path $dir "main.alb") @"
#${name}: a web app (provisional)
use ui
fn home:
    app "$name"
    heading "hello"
    para "this page is built without HTML"
    done
on path "/" do home
serve 8080
"@
            Write-Utf8 (Join-Path $dir ".gitignore") "albus_packages/`n*.db`n"
        }
        finally { Pop-Location }
        Write-Host "Fertig: $dir`nStarten: cd $name ; pwsh $here\albus.ps1 run"
    }
    "run" {
        $file = if ($Rest) { $Rest[0] } else { "main.alb" }
        & $py (Join-Path $here "albus.py") $file
        exit $LASTEXITCODE
    }
    "pkg" { & $py (Join-Path $here "pkg.py") @Rest; exit $LASTEXITCODE }
    "test" { & $py (Join-Path $here "pkg.py") test; exit $LASTEXITCODE }
    "docker" {
        # Kein node_modules, keine Datenbank, keine Schlüssel im Docker-Kontext (`**/`-Muster)
        $name = Split-Path (Get-Location) -Leaf
        if (-not (Test-Path "main.alb")) { throw "Hier gibt es keine main.alb" }
        Write-Utf8 "Dockerfile" @"
FROM python:3.12-slim
WORKDIR /app
COPY albus/ /albus/
COPY . /app/
EXPOSE 8080
CMD ["python", "/albus/albus.py", "main.alb"]
"@
        Write-Utf8 ".dockerignore" "**/node_modules`n**/.next`n**/*.db`n**/.env`n**/.git`n"
        Write-Utf8 "Caddyfile.snippet" @"
$name.example.com {
    reverse_proxy $name:8080
}
"@
        Write-Host "Geschrieben: Dockerfile, .dockerignore, Caddyfile.snippet`nHinweis: Der Ordner albus (albus.py, dbx.py, lib) muss neben das Dockerfile kopiert werden, bevor du baust. Hochladen und Deployen machst du selbst."
    }
    default {
        Get-Content $PSCommandPath -TotalCount 7 | ForEach-Object { $_ -replace '^# ?', '' }
    }
}
