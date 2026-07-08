# 开发模式启动（前后端热重载）

Write-Host "开发模式启动..." -ForegroundColor Cyan

# Start backend in background
$backendJob = Start-Job -ScriptBlock {
    Set-Location "D:\desktop\模拟人物系统\backend"
    python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
}

Start-Sleep -Seconds 2

# Start frontend dev server
Set-Location "D:\desktop\模拟人物系统\frontend"
Write-Host ""
Write-Host "前端开发服务：http://localhost:5173" -ForegroundColor Green
Write-Host "后端 API：http://localhost:8000" -ForegroundColor Green
Write-Host "API 文档：http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""
npm run dev
