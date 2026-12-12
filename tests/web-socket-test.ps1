# Echter Socket-Test fuer den albus-Webserver: C:\Dev\coding-langs\albus\tests\web-socket-test.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$port = (New-Object System.Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0))
$port.Start(); $p = $port.LocalEndpoint.Port; $port.Stop()
$prog = Join-Path ([IO.Path]::GetTempPath()) "albus-web-test.alb"
(Get-Content (Join-Path $root 'examples\guestbook.alb') -Raw) -replace 'serve 8080', "serve $p" | Set-Content $prog -Encoding utf8
$proc = Start-Process python -ArgumentList "`"$root\albus.py`"", "`"$prog`"" -PassThru -WindowStyle Hidden
$fail = 0
function Check($name, $ok) { if ($ok) { "ok    $name" } else { "FAIL  $name"; $script:fail++ } }
try {
    $base = "http://127.0.0.1:$p"
    for ($i = 0; $i -lt 50; $i++) { try { $r = Invoke-WebRequest "$base/" -UseBasicParsing; break } catch { Start-Sleep -Milliseconds 100 } }
    Check 'GET / is 200 html' ($r.StatusCode -eq 200 -and $r.Headers['Content-Type'] -like 'text/html*')
    $r = Invoke-WebRequest "$base/add" -Method Post -Body @{ text = 'hello <b>' } -UseBasicParsing
    Check 'POST /add redirects to / and shows escaped entry' ($r.Content -like '*hello &lt;b&gt;*')
    try { Invoke-WebRequest "$base/nope" -UseBasicParsing | Out-Null; Check '404' $false } catch { Check '404' ($_.Exception.Response.StatusCode.value__ -eq 404) }
    Check 'server still alive' ((Invoke-WebRequest "$base/" -UseBasicParsing).StatusCode -eq 200)
    # Teil 2: Sitzung, Cookie, dynamischer Pfad, JSON
    $prog2 = Join-Path ([IO.Path]::GetTempPath()) "albus-web-test2.alb"
    $src2 = @'
fn who:
    return session_get "name"
fn login with name:
    session_set "name" and name
    return "in"
fn user with id:
    init record r
    save id to field "id" of r
    return json_of r
on path "/who" do who
on path "/login" do login
on path "/user/:id" do user
serve PORT
'@
    $port2 = New-Object System.Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
    $port2.Start(); $p2 = $port2.LocalEndpoint.Port; $port2.Stop()
    $src2 = $src2 -replace 'PORT', $p2
    Set-Content $prog2 $src2 -Encoding utf8
    $proc2 = Start-Process python -ArgumentList "`"$root\albus.py`"", "`"$prog2`"" -PassThru -WindowStyle Hidden
    $b2 = "http://127.0.0.1:$p2"
    for ($i = 0; $i -lt 50; $i++) { try { Invoke-WebRequest "$b2/who" -UseBasicParsing | Out-Null; break } catch { Start-Sleep -Milliseconds 100 } }
    $sess = New-Object Microsoft.PowerShell.Commands.WebRequestSession
    $r = Invoke-WebRequest "$b2/login?name=Ann" -WebSession $sess -UseBasicParsing
    $sc = $r.Headers['Set-Cookie']
    Check 'session cookie is HttpOnly + SameSite' ($sc -like 'albus_sid=*' -and $sc -like '*HttpOnly*' -and $sc -like '*SameSite=Lax*')
    Check 'same browser remembers name' ((Invoke-WebRequest "$b2/who" -WebSession $sess -UseBasicParsing).Content -eq 'Ann')
    Check 'other browser sees nothing' ((Invoke-WebRequest "$b2/who" -UseBasicParsing).Content -eq '')
    $j = Invoke-WebRequest "$b2/user/7" -UseBasicParsing
    Check 'dynamic path answers json' ($j.Headers['Content-Type'] -like 'application/json*' -and $j.Content -eq '{"id": "7"}')
} finally { if ($proc2 -and -not $proc2.HasExited) { Stop-Process $proc2.Id -Force }; if ($proc -and -not $proc.HasExited) { Stop-Process $proc.Id -Force } }
if ($fail) { "$fail failed"; exit 1 } else { 'all ok' }
