$msvc = "F:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207"
$sdk = "F:\Windows Kits\10"
$sdkVer = "10.0.26100.0"

$env:PATH = "$msvc\bin\Hostx64\x64;$sdk\bin\$sdkVer\x64;$env:PATH"
$env:INCLUDE = "$msvc\include;$sdk\Include\$sdkVer\ucrt;$sdk\Include\$sdkVer\shared;$sdk\Include\$sdkVer\um;$sdk\Include\$sdkVer\winrt;$sdk\Include\$sdkVer\cppwinrt"
$env:LIB = "$msvc\lib\x64;$sdk\Lib\$sdkVer\ucrt\x64;$sdk\Lib\$sdkVer\um\x64"

Set-Location "f:\上位机软件\picture-3d\torchmcubes-master"
if (Test-Path build) { Remove-Item -Recurse -Force build }

Write-Host "=== Configuring CMake ==="
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release

if ($LASTEXITCODE -ne 0) {
    Write-Host "CMake configuration failed!"
    exit 1
}

Write-Host "=== Building ==="
cmake --build build --config Release

if ($LASTEXITCODE -ne 0) {
    Write-Host "Build failed!"
    exit 1
}

Write-Host "=== Installing ==="
pip install .