param(
    [string]$ServiceName = "kash-store-postgres",
    [string]$Cloud = "google-southamerica-east1",
    [string]$Plan = $env:AIVEN_PLAN
)

$ErrorActionPreference = "Stop"

if (-not $Plan) {
    $Plan = "hobbyist"
}

$missing = @()
if (-not $env:AIVEN_EMAIL) { $missing += "AIVEN_EMAIL" }
if (-not $env:AIVEN_TOKEN) { $missing += "AIVEN_TOKEN" }
if (-not $env:AIVEN_PROJECT) { $missing += "AIVEN_PROJECT" }

if ($missing.Count -gt 0) {
    Write-Host "Faltam variaveis para criar a nuvem Aiven: $($missing -join ', ')"
    Write-Host ""
    Write-Host "Crie um token pessoal no Aiven e rode nesta mesma janela:"
    Write-Host '$env:AIVEN_EMAIL="seu-email@exemplo.com"'
    Write-Host '$env:AIVEN_TOKEN="seu-token-aiven"'
    Write-Host '$env:AIVEN_PROJECT="seu-projeto"'
    Write-Host '$env:AIVEN_PLAN="hobbyist"'
    Write-Host '.\scripts\aiven_setup_check.ps1'
    exit 2
}

$avn = Get-Command avn -ErrorAction SilentlyContinue
if ($avn) {
    $avnPath = $avn.Source
} else {
    $userAiven = Join-Path $env:APPDATA "Python\Python314\Scripts\avn.exe"
    if (-not (Test-Path $userAiven)) {
        py -m pip install --user aiven-client
    }
    if (-not (Test-Path $userAiven)) {
        throw "avn.exe nao encontrado apos instalar aiven-client."
    }
    $avnPath = $userAiven
}

Write-Host "Login no Aiven com token..."
$env:AIVEN_TOKEN | & $avnPath user login $env:AIVEN_EMAIL --token

Write-Host "Conferindo servico '$ServiceName'..."
$serviceExists = $true
try {
    & $avnPath service get $ServiceName --project $env:AIVEN_PROJECT --json *> $null
} catch {
    $serviceExists = $false
}

if (-not $serviceExists) {
    Write-Host "Criando PostgreSQL no Aiven: service=$ServiceName cloud=$Cloud plan=$Plan project=$env:AIVEN_PROJECT"
    & $avnPath service create $ServiceName `
        --service-type pg `
        --cloud $Cloud `
        --plan $Plan `
        --project $env:AIVEN_PROJECT `
        --no-fail-if-exists
} else {
    Write-Host "Servico ja existe. Vou reutilizar."
}

Write-Host "Aguardando servico ficar RUNNING..."
& $avnPath service wait $ServiceName --project $env:AIVEN_PROJECT

Write-Host "Obtendo URI PostgreSQL..."
$databaseUrl = (& $avnPath service connection-info pg uri $ServiceName --project $env:AIVEN_PROJECT --sslmode require).Trim()
if (-not $databaseUrl) {
    throw "Nao consegui obter a URI de conexao do Aiven."
}

$uri = [System.Uri]$databaseUrl
$userParts = $uri.UserInfo.Split(":", 2)
$dbUser = [System.Uri]::UnescapeDataString($userParts[0])
$dbPass = [System.Uri]::UnescapeDataString($userParts[1])
$dbName = $uri.AbsolutePath.TrimStart("/")

$envContent = @(
    "DB_HOST=$($uri.Host)",
    "DB_USER=$dbUser",
    "DB_PASS=$dbPass",
    "DB_NAME=$dbName",
    "DB_PORT=$($uri.Port)"
) -join [Environment]::NewLine

Set-Content -Path ".env" -Value $envContent -Encoding UTF8
Write-Host ".env atualizado com DB_HOST, DB_USER, DB_PASS, DB_NAME e DB_PORT."

Write-Host "Instalando dependencias Python..."
py -m pip install -r requirements.txt

Write-Host "Criando schema e carregando catalogo..."
py -c "import sys; sys.path.insert(0, 'src'); import db; print(db.test_connection()); db.init_database(); print('Schema e seed aplicados no Aiven')"

Write-Host "Pronto: KASH STORE esta no PostgreSQL Aiven."
