# 项目文件结构与检阅指南

> 项目根目录：`rees46-cosmetics-analytics/`  
> 数据来源：REES46 / Open CDP 美妆电商行为事件（2019-10-01 至 2020-02-29，UTC）

## 推荐检阅顺序

1. **[README.md](README.md)** — 项目简介、关键发现、图片、可视化设计说明与复现步骤。
2. **[reports/figures/](reports/figures/)** — 6 张编辑风格静态图（FIG.01–06）。
3. **[reports/findings.md](reports/findings.md)** — 完整分析报告：清洗、漏斗、留存、分层、建议、局限。
4. **看板** — 运行 `streamlit run src/app.py`（仅需仓库里的聚合数据）；或阅读 `src/app.py`。
5. **代码** — `src/analyze.py`（口径与 SQL）、`src/make_figures.py`（图表视觉实现）、`tests/`（一致性测试）。

## 文件树

```text
rees46-cosmetics-analytics/
│
├── README.md                         # 项目主页：亮点、图表、设计灵感、复现步骤
├── FILE_STRUCTURE.md                 # 本文件：结构和检阅指南
├── readme2.md                        # 一键启动器 exe 的实现说明、行为矩阵、构建方式与整合稿
├── 启动美妆数据看板.exe               # 本地一键启动器（.gitignore 的 *.exe 规则排除，不上传）
├── requirements.txt                  # 固定版本依赖（DuckDB / pandas / Plotly / Streamlit 等）
├── .gitignore                        # 忽略 .venv、data/raw、data/processed、缓存等
│
├── .streamlit/
│   └── config.toml                   # Streamlit 暖象牙主题与配色
│
├── scripts/
│   ├── download_dataset.py           # 从 Kaggle 公共接口下载；支持断点续传（约 430 MiB）
│   └── extract_dataset.py            # 校验并解压 5 个月度 CSV 到 data/raw/extracted/
│
├── launcher/
│   ├── Launcher.cs                   # 原生 C# 启动器源码（.NET Framework 4.8）：选端口、起 Streamlit、健康检查、开浏览器、Job Object 清理
│   └── build_exe.ps1                 # 用 Windows 自带 csc.exe 重新编译 exe，并复制到项目根目录
│
├── src/
│   ├── __init__.py
│   ├── config.py                     # 项目路径集中配置
│   ├── build_database.py             # CSV → DuckDB：events（原始）+ events_clean（去重）
│   ├── analyze.py                    # 核心聚合与 SQL：漏斗/cohort/复购/RFM/品牌/时段等
│   ├── rfm.py                        # RFM 八分层规则（纯函数，便于测试）
│   ├── make_figures.py               # 6 张编辑风格图的 Matplotlib 实现
│   └── app.py                        # Streamlit + Plotly 交互看板（5 页，暖象牙 editorial 主题）
│
├── tests/
│   ├── test_rfm.py                   # RFM 分类边界测试
│   └── test_artifacts.py             # 指标/分层/漏斗/cohort/第二单曲线一致性测试
│
├── dashboard_data/                   # 已提交的聚合结果（16 个小 parquet，约 0.1 MB）
│   ├── overview_monthly.parquet      # 月度：事件、活跃、会话、买家、订单、成交额、客单价
│   ├── overview_daily.parquet        # 日度：事件、会话、买家、订单、成交额
│   ├── event_mix.parquet             # 四类事件数量与占比
│   ├── funnel_overall.parquet        # 会话漏斗（严格顺序 + 不限制顺序）
│   ├── funnel_monthly.parquet        # 月度漏斗与转化率
│   ├── purchase_session_composition.parquet  # 购买会话行为构成
│   ├── orders_per_buyer.parquet      # 每个买家的购买会话数分布
│   ├── cohort_retention.parquet      # 首购月度 cohort 留存矩阵
│   ├── repurchase_timing.parquet     # 第二单距首单天数的累计曲线
│   ├── behavior_segments.parquet     # 用户行为分层（人数、成交额、占比）
│   ├── rfm_segments.parquet          # RFM 八分层（买家数、成交额、平均 RFM）
│   ├── brand_revenue.parquet         # 品牌成交额（含未标注品牌）
│   ├── price_bands.parquet           # 价格带：件数/成交额及占比
│   ├── order_time_heatmap.parquet    # 星期 × 小时订单数/成交额
│   ├── orders_by_hour.parquet        # 小时维度订单汇总
│   └── orders_by_weekday.parquet     # 星期维度订单汇总
│
├── reports/
│   ├── metrics.json                  # 关键指标汇总（可被程序读取）
│   ├── findings.md                   # 详细分析报告
│   └── figures/                      # 6 张静态图（180 dpi，统一 editorial 主题）
│       ├── 01_funnel.png             # FIG.01 渐变锥形漏斗 + 流失卡片
│       ├── 02_retention_heatmap.png  # FIG.02 圆角 cohort 热力图 + 关键数字
│       ├── 03_repurchase_timing.png  # FIG.03 第二单累计曲线（中位 22 天）
│       ├── 04_behavior_segments.png  # FIG.04 200 点 Waffle + 哑铃图
│       ├── 05_rfm_segments.png       # FIG.05 RFM 气泡矩阵
│       └── 06_order_punchcard.png    # FIG.06 订单 Punch Card（六档离散色阶）
│
├── data/                             # 本地数据，.gitignore 排除（约 4.5 GB）
│   ├── README.md                     # 数据目录说明与重建命令（此文件提交）
│   ├── raw/                          # 原始 zip + 解压后的 5 个月度 CSV
│   └── processed/
│       └── rees46.duckdb             # 原始表 events + 去重表 events_clean
│
└── .venv/                            # 本地 Python 3.13 虚拟环境，.gitignore 排除（保留用于运行）
```

项目根目录（与 `README.md`、`src`、`.venv` 同级）还有一个构建好的本地启动器：

```text
启动美妆数据看板.exe
```

它约 15 KiB（15,360 字节），双击即可启动看板；被 `.gitignore` 的 `*.exe` 规则排除，**不随 Git 提交、不上传 GitHub**，不属于 44 个跟踪文件。详见 [readme2.md](readme2.md)。

## 数据流（复现顺序）

```text
scripts/download_dataset.py            → data/raw/*.zip
scripts/extract_dataset.py             → data/raw/extracted/*.csv
src/build_database.py                  → data/processed/rees46.duckdb (events, events_clean)
src/analyze.py                         → dashboard_data/*.parquet + reports/metrics.json
src/make_figures.py                    → reports/figures/01–06*.png
src/app.py (Streamlit)                 → 只读 dashboard_data/ + reports/metrics.json
tests/*                                → 校验分类规则与聚合结果的一致性
```

## 当前状态

- **代码/报告**：已完成；8 个单元与一致性测试通过；5 个 Streamlit 页面 AppTest 通过。
- **一键启动器**：已构建并做冒烟测试（exe 启动 → health 200 → 关闭控制器后端口释放）。
- **Git**：已推送到 GitHub（`main` 跟踪 `origin/main`）；当前 44 个跟踪文件，首次提交为 `51e5db9`。
- **不进 Git 的内容**：`.venv/`、`data/raw/`、`data/processed/`、`.idea/`、`logs/`、构建缓存等；已在 `.gitignore` 中排除。
- **已清理**：测试过程中产生的 `.tmp/`、`wheelhouse/`、`.cache/`、`__pycache__/`、`launcher/dist/`、`logs/` 等已删除。项目根目录只保留可读源码、文档、聚合数据和运行环境。

## 快速自检

```powershell
# 以下命令在项目根目录（与 README.md 同级）执行

# 测试
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 打开交互看板（http://localhost:8501）
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

需要重新生成数据/图片时，按 `README.md` 的“如何复现”从下载步骤开始执行即可。
