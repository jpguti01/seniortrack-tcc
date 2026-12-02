# Sobe o backend em 127.0.0.1:8082 contra o PostgreSQL sintetico de ensaio
# (container seniortrack-revisao-dez, porta 55433). Nao substitui processos.
param([switch]$Compilar)
$ErrorActionPreference = 'Stop'
$raiz = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$backend = Join-Path $raiz 'telemonitoramento-backend'
$jar = Join-Path $backend 'target/TelemonitoramentoIdosos-1.0-SNAPSHOT.jar'
$jdk21 = Join-Path $raiz '.local-backups/tools/jdk-21.0.13+9'
$runtime = Join-Path $raiz '.local-backups/runtime'
New-Item -ItemType Directory -Path $runtime -Force | Out-Null

if (Get-NetTCPConnection -State Listen -LocalPort 8082 -ErrorAction SilentlyContinue) {
    throw 'A porta 8082 ja esta ocupada.'
}
if ($Compilar -or !(Test-Path -LiteralPath $jar)) {
    $env:JAVA_HOME = $jdk21
    Push-Location $backend
    try { & './mvnw.cmd' -q '-DskipTests' package } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'Falha na compilacao.' }
}
$argumentos = @('-Xmx512m', '-jar', "`"$jar`"", '--server.port=8082',
    '--spring.datasource.url=jdbc:postgresql://127.0.0.1:55433/seniortrack_dez',
    '--spring.datasource.password=ensaio_sintetico_local', '--spring.jpa.show-sql=false',
    '--firebase.credentials.path=', '--notificacao.twilio.from-sms=',
    '--notificacao.twilio.from-whatsapp=', '--notificacao.webhook.url=')
$java = Join-Path $jdk21 'bin/java.exe'
$processo = Start-Process $java -ArgumentList $argumentos -WindowStyle Hidden -PassThru `
    -WorkingDirectory $backend `
    -RedirectStandardOutput (Join-Path $runtime 'dez-8082.log') `
    -RedirectStandardError (Join-Path $runtime 'dez-8082.err.log')
$processo.Id | Set-Content (Join-Path $runtime 'dez-8082.pid')

$fim = (Get-Date).AddSeconds(120)
do {
    Start-Sleep -Seconds 3
    try { $pronto = (Invoke-WebRequest -Uri 'http://127.0.0.1:8082/auth/opcoes' -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200 }
    catch { $pronto = $false }
} while (-not $pronto -and (Get-Date) -lt $fim)
if (-not $pronto) { throw "Backend nao respondeu em 120 s. Veja $runtime\dez-8082.err.log" }
Write-Output "Backend pronto em http://127.0.0.1:8082 (PID $($processo.Id))."
