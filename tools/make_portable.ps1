param(
    [string]$PythonVersion = "3.12.10"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $root "runtime"
$pythonDir = Join-Path $runtimeDir "python"
$pythonExe = Join-Path $pythonDir "python.exe"
$requirements = Join-Path $root "requirements.txt"

if (Test-Path $pythonExe) {
    Write-Host "Portable Python already exists: $pythonExe"
} else {
    New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null
    $zipPath = Join-Path $runtimeDir "python-embed.zip"
    $url = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
    Write-Host "Downloading $url"
    Invoke-WebRequest -Uri $url -OutFile $zipPath
    Expand-Archive -Path $zipPath -DestinationPath $pythonDir -Force
    Remove-Item -LiteralPath $zipPath -Force

    $pth = Get-ChildItem -LiteralPath $pythonDir -Filter "*._pth" | Select-Object -First 1
    if (Test-Path $pth) {
        $pthPath = $pth.FullName
        $lines = Get-Content -LiteralPath $pthPath
        $lines = $lines | ForEach-Object {
            if ($_ -match "^#\s*import site") { "import site" } else { $_ }
        }
        $lines = @("python312.zip", ".", "Lib\site-packages", "import site")
        Set-Content -LiteralPath $pthPath -Value $lines -Encoding ASCII
    }
}

$pipPath = Join-Path $env:TEMP "get-pip.py"
Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $pipPath
& $pythonExe $pipPath --no-warn-script-location
Remove-Item -LiteralPath $pipPath -Force

Write-Host "Installing requirements into portable runtime..."
& $pythonExe -m pip install -r $requirements
Write-Host "Portable runtime ready. Double-click start.bat to launch."
