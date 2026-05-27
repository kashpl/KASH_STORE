param(
    [Parameter(Mandatory = $true)]
    [string]$Entry,

    [string]$DisplayName = "KASH STORE"
)

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location -LiteralPath $Root

function New-PythonCandidate {
    param(
        [Parameter(Mandatory = $true)][string]$File,
        [string[]]$Args = @()
    )
    [pscustomobject]@{ File = $File; Args = $Args }
}

function Test-PythonCandidate {
    param([Parameter(Mandatory = $true)]$Candidate)

    try {
        $output = & $Candidate.File @($Candidate.Args + @("-c", "import sys, tkinter; print(sys.executable)")) 2>$null
        if ($LASTEXITCODE -eq 0 -and $output) {
            return $true
        }
    } catch {
        return $false
    }
    return $false
}

function Find-Python {
    $candidates = @()

    if ($env:KASH_PYTHON) {
        $candidates += New-PythonCandidate -File $env:KASH_PYTHON
    }
    if ($env:PYTHON_EXE) {
        $candidates += New-PythonCandidate -File $env:PYTHON_EXE
    }

    $candidates += New-PythonCandidate -File "py" -Args @("-3")
    $candidates += New-PythonCandidate -File "py"
    $candidates += New-PythonCandidate -File "python"
    $candidates += New-PythonCandidate -File "python3"

    $searchRoots = @(
        (Join-Path $env:LocalAppData "Programs\Python"),
        $env:ProgramFiles,
        ${env:ProgramFiles(x86)}
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }

    foreach ($base in $searchRoots) {
        Get-ChildItem -LiteralPath $base -Recurse -Filter python.exe -ErrorAction SilentlyContinue |
            Sort-Object FullName -Descending |
            ForEach-Object { $candidates += New-PythonCandidate -File $_.FullName }
    }

    foreach ($candidate in $candidates) {
        if (Test-PythonCandidate -Candidate $candidate) {
            return $candidate
        }
    }

    throw @"
Python nao foi encontrado pelo Windows.

Abrir pela IDE nao garante que o comando Python exista para o .bat.
Instale o Python marcando "Add python.exe to PATH" ou configure:

setx KASH_PYTHON "C:\caminho\para\python.exe"
"@
}

function Invoke-Candidate {
    param(
        [Parameter(Mandatory = $true)]$Candidate,
        [Parameter(Mandatory = $true)][string[]]$ExtraArgs
    )
    & $Candidate.File @($Candidate.Args + $ExtraArgs)
    return $LASTEXITCODE
}

if (-not (Test-Path -LiteralPath ".env")) {
    throw "Arquivo .env nao encontrado. O sistema usa somente o banco da Aiven."
}

if (-not (Test-Path -LiteralPath $Entry)) {
    throw "Arquivo de entrada nao encontrado: $Entry. Extraia o ZIP antes de abrir o .bat."
}

$python = Find-Python
$venvPython = Join-Path $Root ".venv\Scripts\python.exe"
$useVenv = $true

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Criando ambiente virtual local..."
    $code = Invoke-Candidate -Candidate $python -ExtraArgs @("-m", "venv", ".venv")
    if ($code -ne 0) {
        Write-Host "Nao foi possivel criar .venv. Vou tentar usar o Python encontrado diretamente."
        $useVenv = $false
    }
}

if ($useVenv -and (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Instalando/verificando dependencias..."
    & $venvPython -m ensurepip --upgrade | Out-Null
    & $venvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Host "Falha ao instalar dependencias na .venv."
        Write-Host "Vou tentar abrir com o Python principal, caso ele ja tenha psycopg instalado."
        $useVenv = $false
    }
}

if ($useVenv) {
    Write-Host "Abrindo $DisplayName..."
    & $venvPython $Entry
    exit $LASTEXITCODE
}

$dependencyCheck = Invoke-Candidate -Candidate $python -ExtraArgs @("-c", "import psycopg, tkinter")
if ($dependencyCheck -ne 0) {
    throw @"
Nao consegui usar este Python porque falta alguma dependencia.

Rode manualmente:
python -m pip install -r requirements.txt

Se voce usa uma IDE, configure a variavel KASH_PYTHON apontando para o python.exe dessa IDE/ambiente.
"@
}

Write-Host "Abrindo $DisplayName com Python principal..."
$code = Invoke-Candidate -Candidate $python -ExtraArgs @($Entry)
exit $code
