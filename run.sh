#!/usr/bin/env bash
# FlightIQ — 本地一键启动脚本（先确保已运行过 train_models.py）
set -e
cd "$(dirname "$0")"

echo ">>> 启动 Flask 后端 (http://127.0.0.1:5000)"
source venv/bin/activate
python backend/app.py &
BACKEND_PID=$!
sleep 3
if ! kill -0 $BACKEND_PID 2>/dev/null; then
  echo "后端启动失败，请先运行: source venv/bin/activate && python backend/train_models.py"
  exit 1
fi

echo ">>> 启动前端 (http://localhost:5173)"
cd frontend && npm run dev &
FRONTEND_PID=$!

echo ""
echo "后端 PID: $BACKEND_PID  前端 PID: $FRONTEND_PID"
echo "在浏览器打开 http://localhost:5173 使用 FlightIQ"
echo "按 Ctrl+C 停止前后端"
wait $BACKEND_PID $FRONTEND_PID
