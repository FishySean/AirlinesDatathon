# 模型文件目录

本目录下的 `.pkl` 文件（delay_model.pkl、cancel_model.pkl、encoders.pkl、route_stats.pkl）因体积超过 GitHub 限制，未纳入仓库。

**Clone 后请先准备数据并训练：**

1. 将 `first-data.csv`、`second-data.csv` 放入项目根目录的 `data/` 文件夹。
2. 在项目根目录执行：
   ```bash
   source venv/bin/activate   # 或先 python -m venv venv && pip install -r backend/requirements.txt
   python backend/train_models.py
   ```
3. 训练完成后本目录下会生成上述 `.pkl` 文件，即可启动后端。

详见项目根目录的 **START_HERE.md** 与 **docs/使用教程.md**。
