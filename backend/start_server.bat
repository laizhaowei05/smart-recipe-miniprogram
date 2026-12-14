@echo off
chcp 65001 >nul
echo ========================================
echo   AI食谱后端服务 - 快速启动脚本
echo ========================================
echo.

echo [1/3] 检查Python环境...
python --version
if errorlevel 1 (
    echo ❌ Python未安装或未添加到PATH
    pause
    exit /b 1
)
echo ✅ Python环境正常
echo.

echo [2/3] 检查依赖包...
python -c "import flask; import ultralytics; import onnxruntime" 2>nul
if errorlevel 1 (
    echo ⚠️  检测到缺少依赖,正在安装...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ❌ 依赖安装失败
        pause
        exit /b 1
    )
    echo ✅ 依赖安装完成
) else (
    echo ✅ 依赖包已安装
)
echo.

echo [3/3] 启动后端服务...
echo.
echo ========================================
echo   服务即将启动
echo ========================================
echo   - 本地访问: http://127.0.0.1:5000
echo   - 局域网访问: http://10.141.97.151:5000
echo   - 按 Ctrl+C 停止服务
echo ========================================
echo.

python app.py
