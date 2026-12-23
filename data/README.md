# `data/` — 本地数据（不提交到 Git）

这个目录只保存在本机，已经被 `.gitignore` 忽略，不会进入 GitHub 仓库。

| 路径 | 大小 | 说明 |
|---|---:|---|
| `raw/ecommerce-events-history-in-cosmetics-shop.zip` | 约 430 MiB（450.9 MB） | Kaggle 原始压缩包，含 5 个月度 CSV |
| `raw/extracted/2019-Oct.csv` | 460.2 MB | 2019 年 10 月行为事件 |
| `raw/extracted/2019-Nov.csv` | 520.6 MB | 2019 年 11 月行为事件 |
| `raw/extracted/2019-Dec.csv` | 396.1 MB | 2019 年 12 月行为事件 |
| `raw/extracted/2020-Jan.csv` | 478.5 MB | 2020 年 1 月行为事件 |
| `raw/extracted/2020-Feb.csv` | 466.2 MB | 2020 年 2 月行为事件 |
| `processed/rees46.duckdb` | 约 2.0 GB | DuckDB 数据库，包含 `events`（原始 20,692,840 行）与 `events_clean`（去重后 19,583,742 行） |

## 重新生成

```powershell
.\.venv\Scripts\python.exe scripts\download_dataset.py
.\.venv\Scripts\python.exe scripts\extract_dataset.py
.\.venv\Scripts\python.exe -m src.build_database
```

## 提交到 GitHub 的内容

原始数据与 DuckDB 文件不提交。看板和报告使用的是已提交的小型聚合结果：

- `../dashboard_data/*.parquet`（约 0.1 MB）
- `../reports/metrics.json`、`../reports/findings.md`、`../reports/figures/*.png`

这样看板无需 2.4 GB 原始数据也能运行，同时也方便审阅和复现原始计算过程。
