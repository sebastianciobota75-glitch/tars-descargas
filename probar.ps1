# Sirve una versión nueva desde este mismo equipo, vuelve a abrir TARS y mira si la pone.
$t = "$env:LOCALAPPDATA\TARS"
$sale = "$env:RUNNER_TEMP\sale-$($args[0]).txt"
$a = @('-X', 'utf8', '.\actualiza_real.py', $t, '.\prueba.clave') + $args
$p = Start-Process "$env:RUNNER_TEMP\py\tars-nucleo.exe" -ArgumentList $a -PassThru -NoNewWindow -RedirectStandardOutput $sale -RedirectStandardError "$sale.err"
$null = $p.Handle
while (-not (Select-String -Path $sale -Pattern 'Sirvo' -Quiet -ErrorAction SilentlyContinue)) { if ($p.HasExited) { Get-Content $sale, "$sale.err"; throw 'No ha podido prepararla' }; Start-Sleep 2 }
Get-Process tars-escritorio -ErrorAction SilentlyContinue | Stop-Process
Start-Sleep 20
Start-Process "$t\tars-escritorio.exe" -ArgumentList '--oculto' -WorkingDirectory $t
$p.WaitForExit()
Get-Content $sale, "$sale.err"
Get-Process tars-escritorio, tars-nucleo -ErrorAction SilentlyContinue | Format-Table Name, Id, Path
if (-not (Get-Process tars-nucleo -ErrorAction SilentlyContinue)) { throw 'TARS no ha quedado en marcha' }
exit $p.ExitCode
