$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Invoke-AuroraStep($Program, [string[]] $Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed running $Program $Arguments" }
}
if (!(Test-Path .venv\Scripts\python.exe)) {
    Invoke-AuroraStep py @('-3.12','-m','venv','.venv')
}
$Python = '.\.venv\Scripts\python.exe'
Invoke-AuroraStep $Python @('-m','pip','install','torch==2.16.0','--index-url','https://download.pytorch.org/whl/cpu')
Invoke-AuroraStep $Python @('-m','pip','install','-r','requirements.txt')
if (!(Test-Path frontend\dist\index.html)) {
    Invoke-AuroraStep npm.cmd @('--prefix','frontend','ci')
    Invoke-AuroraStep npm.cmd @('--prefix','frontend','run','build')
}
Invoke-AuroraStep $Python @('-m','alembic','upgrade','head')
Invoke-AuroraStep $Python @('-m','uvicorn','backend.app.main:app','--host','127.0.0.1')
