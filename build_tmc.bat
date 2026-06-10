@echo off
call "F:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" > nul 2>&1
echo VS Environment loaded.
echo Testing cl.exe...
cl.exe 2>&1 | findstr "Microsoft"
echo.
echo PATH check:
where pip
echo.
echo Building torchmcubes...
pip install "F:\上位机软件\picture-3d\torchmcubes-master"
echo.
echo Done! Exit code: %ERRORLEVEL%
pause