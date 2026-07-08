# 大模型辅助人物资料库系统 - 一键启动脚本

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "  大模型辅助人物资料库系统 启动中..." -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

# Check AI API key
if (-not $env:DEEPSEEK_API_KEY -and -not $env:ANTHROPIC_API_KEY) {
    Write-Host ""
    Write-Host "[警告] 未检测到 DEEPSEEK_API_KEY 或 ANTHROPIC_API_KEY 环境变量" -ForegroundColor Yellow
    Write-Host "  AI功能（提取/观点分析/标签生成）将无法使用" -ForegroundColor Yellow
    Write-Host "  请设置：`$env:DEEPSEEK_API_KEY = 'your-key'" -ForegroundColor Yellow
    Write-Host ""
}

# Install backend dependencies
Write-Host "[1/4] 安装后端依赖..." -ForegroundColor Green
Set-Location "$PSScriptRoot\backend"
pip install -r requirements.txt -q

# Install frontend dependencies
Write-Host "[2/4] 安装前端依赖..." -ForegroundColor Green
Set-Location "$PSScriptRoot\frontend"
npm install --silent

# Build frontend
Write-Host "[3/4] 构建前端..." -ForegroundColor Green
npm run build

# Start backend (which serves frontend)
Write-Host "[4/4] 启动服务..." -ForegroundColor Green
Set-Location "$PSScriptRoot\backend"
Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "  访问地址：http://localhost:8000" -ForegroundColor Green
Write-Host "  API文档：http://localhost:8000/docs" -ForegroundColor Green
Write-Host "  按 Ctrl+C 停止服务" -ForegroundColor Gray
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""
python -m uvicorn main:app --host 0.0.0.0 --port 8000
