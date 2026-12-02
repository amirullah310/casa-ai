@echo off
setlocal
set "YOLO_CONFIG_DIR=%~dp0.cache\yolo"
set "CASA_YOLO=%~dp0backend\venv\Scripts\yolo.exe"
if not exist "%CASA_YOLO%" set "CASA_YOLO=yolo.exe"
if not exist "%YOLO_CONFIG_DIR%\Ultralytics\settings.json" (
    "%CASA_YOLO%" settings "runs_dir=%~dp0runs" "datasets_dir=%~dp0train model\dataset" "weights_dir=%~dp0weights" >nul
    if errorlevel 1 exit /b 1
)
"%CASA_YOLO%" %*
exit /b %errorlevel%
