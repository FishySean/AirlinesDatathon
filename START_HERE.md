# FlightIQ — 快速启动（模型已训练好）

**队友请看**：完整使用说明见 **[docs/使用教程.md](docs/使用教程.md)**（环境、训练、启动、界面说明与常见问题）。

在**两个终端**中分别执行：

## 终端 1：启动后端

```bash
cd /Users/para_fish66/Desktop/FlightIQ
source venv/bin/activate
python backend/app.py
```

看到 `Running on http://127.0.0.1:5000` 即表示后端已就绪。

## 终端 2：启动前端

```bash
cd /Users/para_fish66/Desktop/FlightIQ/frontend
npm run dev
```

在浏览器打开终端里显示的地址（一般为 **http://localhost:5173**），选择航司、起降机场、星期与月份，点击 **Analyze Flight** 即可查看预测结果与 FlightIQ 分数。

---

如需重新训练模型（例如换了数据或想用全量数据），请先运行：

```bash
source venv/bin/activate
python backend/train_models.py
```

（使用全量数据会较慢；快速训练可加环境变量：`SAMPLE_ROWS=200000 python backend/train_models.py`）
