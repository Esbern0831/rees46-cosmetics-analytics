# REES46 美妆电商用户行为分析：漏斗、留存与分层运营

## 用 5 个月 2,069 万条真实电商行为事件，回答两个问题：**用户在哪一步流失？谁值得被留下？**
> 技术栈：Python · DuckDB / SQL · pandas · Plotly · Streamlit · Matplotlib

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-2.0-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.69-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)



端到端的数据分析 + 可视化作品：从原始点击流出发，完成数据清洗、指标定义、会话漏斗、月度 cohort 留存、行为分层、RFM 用户价值分群，并将结论做成可交互看板。

**数据**：[eCommerce Events History in Cosmetics Shop](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop)（REES46 / Open CDP，Kaggle）。某中型美妆网店 2019-10-01 至 2020-02-29（UTC）的真实用户行为。

**规模**：原始 20,692,840 行 → 去重后 19,583,742 行；1,639,358 位用户、4,535,941 个会话、54,571 个商品、273 个品牌；事件类型为 `view / cart / remove_from_cart / purchase`，含 `price` 与 `user_session`。

**看板页面**：总览（KPIs + 月度/日度趋势 + 订单 Punch Card）→ 转化漏斗（锥形漏斗 + 流失路径 Sankey + 购买路径构成 + 购物车放弃）→ 留存分析（cohort 热力图 + 第二单累计曲线 + 购买次数分布）→ 用户分层（行为分层 + RFM 气泡矩阵 / Treemap + 运营建议 + 品牌 Treemap）→ 指标口径。

## 可视化设计：

按 *数据关系* 选图：转化/流失用漏斗和流向图，留存用“热力图 + 时间曲线”，部分与整体用 Treemap，用户价值用气泡矩阵，时间节律用 GitHub 式的 Punch Card。

美术上统一为 **warm-ivory editorial style**：暖象牙纸感底色、深墨海军蓝、低饱和青绿 + 金色 + 赤陶色；标题用 STZhongsong（宋体衬线），正文用 Noto Sans SC，数字用 Georgia；使用细线卡片、渐变漏斗、克制的注释和统一页眉/页脚。

Streamlit 看板也同步切换到同一主题：暖纸背景、深墨色侧栏、细边框指标卡、衬线页面标题；图表标题和色板全部重新定义，避免“默认主题 + 默认模板”的拼凑感。

**参考案例**

- Tableau Public 上常见的电商/客户分析仪表板会把 **funnel + retention heatmap + RFM segmentation** 放在同一条叙事线上，例如 [E-Commerce Customer Data Analytics](https://public.tableau.com/app/profile/sourav.bhagat/viz/E-CommerceCustomerDataAnalytics/E-CommerceCustomerAnalysisDashboard) 和 GitHub 项目 [srv184/E-Commerce-Customer-Analytics](https://github.com/srv184/E-Commerce-Customer-Analytics)；后者明确列出了漏斗、留存热力图和 RFM 分层的组合。
- Tableau Public 的 [Customer RFM Segmentation Analysis](https://public.tableau.com/app/profile/md.rayhan.hossain3089/viz/CustomerRFMSegmentationAnalysis/RFMCustomerSegmentationDashboard) 与 [Marketing Funnel Performance Dashboard (Olist Dataset)](https://public.tableau.com/app/profile/md.rayhan.hossain3089/viz/MarketingFunnelbyOlist/MarketingFunnelPerformance-Olist) 展示了把分层/漏斗结果做成可扫读仪表板的思路。
- [Financial Times / chart-doctor](https://github.com/Financial-Times/chart-doctor) 的 *Visual Vocabulary* 强调按“要表达的关系”选图：Flow → Sankey / waterfall，Part-to-whole → treemap，Distribution → bubble 等。这直接对应到下面的漏斗流向、RFM Treemap 和气泡矩阵。
- [GitHub commit punchcard — Chris Parmer](https://chris-parmer.com/python/punchcard/) 用 **day × hour bubble heatmap** 表示提交节律（气泡大小和颜色 = 次数）。本项目把同样的视觉语言迁移到“订单的星期 × 小时节律”。

**原图表 → 新图表**

| 位置 | 改造前 | 改造后 | 解决的问题 |
|---|---|---|---|
| 总览 | 两张普通趋势图 + 热力图 | 新增 **GitHub 风格 Punch Card**（气泡大小 + 六档离散色阶 = 订单数） | 一眼看出“周四 + UTC 午间”高峰，六档颜色让高低更易区分 |
| 漏斗页 | 单一横向柱状图 | **锥形漏斗** + **流失路径 Sankey** + 购买会话构成（标签页） | 同时表达“剩下多少”和“流失流向了哪” |
| 留存页 | 热力图 + 简单柱图 | 热力图 + **第二单累计曲线**（标注 7/22/46 天）+ 高亮“只买 1 单”柱 | 从“每月留存多少”进一步回答“第二次什么时候发生” |
| 分层页 | 分组柱状图 + 表格 | **Waffle 用户构成** + **哑铃图**（用户占比 vs 成交额占比）+ **RFM 气泡矩阵** + **Treemap** | 让“1.42% 用户贡献 48.05% 成交额”一眼可见；RFM 不再只是表格 |
| 品牌/价格 | Top 10 柱状图 | **品牌 Treemap**（含未标注/其他）+ 价格带表格 | 同时看到份额集中度与数据缺失的规模 |

## 关键发现

### 1. 漏斗在“加购之后”断裂

- 严格顺序口径（同一会话内：浏览 → 加购 → 购买）：
  - 有浏览的会话 **4,280,701** 个
  - 其中加购 **587,930** 个（浏览→加购 **13.73%**）
  - 其中完成浏览→加购→购买 **71,414** 个（加购→购买 **12.15%**；较浏览会话整体 **1.67%**）
- 全期有 **155,617** 个购买会话，但只有 **45.9%** 走完严格顺序三步；其余来自直接购买、从购物车开始等路径。因此本项目把漏斗定位为**站内流失诊断**，而不是全站成交归因。
- **87.19%** 的加购会话（859,491 / 985,780）没有产生购买；用户层面有 **288,701** 人加购过却从未购买。这是最明确的召回池。
- 不限制行为先后顺序的辅助口径下，浏览→加购→购买三个行为都出现的会话为 106,526 个，整体转化 **2.49%**。

![会话转化漏斗](reports/figures/01_funnel.png)

### 2. 复购用户不到四分之一，却贡献近一半成交额

- 购买用户 **110,518** 人，购买会话 **155,617** 个，成交额 **6,344,593**（原始价格单位），客单价 **40.77**。
- **78.91%** 的买家只下过 1 单；复购用户（≥2 个购买会话）仅 **23,303** 人（买家的 **21.09%**），却贡献 **48.05%** 的成交额。
- 30 日复购率为 **13.71%**（在 91,979 位有完整 30 天观察窗的买家中，12,614 人复购）；有第二单的买家里，P25 / 中位 / P75 的二次购买间隔分别为 **7 / 22 / 46 天**。
- 月度新客留存：首购后第一个月（M1）留存 **8.5%–18.5%**，第二个月（M2）降至 **6.5%–12.8%**。后几个 cohort 观察期较短（右删失），不能直接比较长期留存高低。

![月度留存热力图](reports/figures/02_retention_heatmap.png)

![第二单累计曲线](reports/figures/03_repurchase_timing.png)

### 3. 一次性买家是最大的可激活池；三类重要客户贡献近九成成交额

| 行为分层 | 用户数 | 用户占比 | 成交额占比 |
|---|---:|---:|---:|
| 仅浏览/未加购用户 | 1,240,139 | 75.65% | 0% |
| 加购未购用户 | 288,701 | 17.61% | 0% |
| 一次性购买用户 | 87,215 | 5.32% | 51.95% |
| 复购用户（≥2单） | 23,303 | 1.42% | 48.05% |

![行为分层 waffle 与哑铃图](reports/figures/04_behavior_segments.png)

**RFM 八分层**（R、M 五分位打分；F 按购买会话数规则打分；三项均 ≥3 记为“高”）：

| 分层 | 买家数 | 买家占比 | 成交额占比 | 平均购买会话数 | 平均最近购买距今天数 |
|---|---:|---:|---:|---:|---:|
| 重要发展客户 | 33,059 | 29.91% | 35.95% | 1.27 | 39.9 |
| 重要价值客户 | 8,262 | 7.48% | 27.11% | 4.46 | 28.0 |
| 重要挽留客户 | 24,001 | 21.72% | 24.32% | 1.15 | 115.4 |
| 一般发展客户 | 24,939 | 22.57% | 5.67% | 1.04 | 41.7 |
| 一般挽留客户 | 19,209 | 17.38% | 4.41% | 1.02 | 116.7 |
| 重要保持客户 | 988 | 0.89% | 2.52% | 3.45 | 103.6 |
| 一般价值客户 | 52 | 0.05% | 0.02% | 3.27 | 31.2 |
| 一般保持客户 | 8 | 0.01% | 0.00% | 3.00 | 102.3 |

- 三类“重要”客户（价值/发展/挽留）合计 **59.11%** 的买家，贡献 **87.38%** 的成交额。
- **重要发展客户** 平均购买 1.27 单、最近购买约 39.9 天前，却贡献 35.95% 成交额——把“高消费首购客”转成复购客是最值得做的增长动作。
- **重要挽留客户** 平均最近购买已是 115 天前，贡献 24.32% 成交额，适合做高价值沉睡召回。

![RFM 气泡矩阵](reports/figures/05_rfm_segments.png)

### 4. 高峰下单时段：周四与 UTC 午间最忙

- 订单按购买会话首次发生时间计（原始 UTC）。周四 24,541 单为单日最高；11:00（UTC）单点峰值 1,794 单，该小时合计 10,659 单。

- 把“星期 × 小时”的订单数编码为气泡大小 + **六档离散色阶**（≤500 / 501–900 / 901–1,200 / 1,201–1,400 / 1,401–1,550 / >1,550；GitHub commit punch card 风格），并加上午间与晚间高峰带；比连续色阶更容易一眼区分高低，深夜到清晨是明显低谷。

![订单 Punch Card](reports/figures/06_order_punchcard.png)

### 5. 业务建议（都应当用 A/B 测试验证增量）

1. **首单后 7 / 21 / 30 天分层触达**：针对一次性买家，尤其是“重要发展客户”（高消费、低频率）；用第二单优惠、套装推荐、补货提醒，目标是把第二单转化率拉起来。间隔依据来自二次购买分布（中位 22 天），不是因果结论。
2. **加购未购召回**：288,701 位“加购未购”用户 + 859,491 个未成交加购会话；可从高客单购物车、加购后 24–72 小时未购、跨品类组合等维度分层测试提醒策略。
3. **维护核心复购者**：重要价值客户平均 4.46 单、贡献 27.11% 成交额，适合会员等级、积分、专属权益；监控复购率和留存，不要只促销。
4. **高价值沉睡召回时保留控制组**：避免把自然回访误判成触达效果。

## 项目结构

```text
rees46-cosmetics-analytics/
├── README.md
├── readme2.md                     # 一键启动器 exe 的说明与构建方式
├── 启动美妆数据看板.exe           # 本地一键启动器（.gitignore 忽略，不上传）
├── requirements.txt
├── .gitignore
├── .streamlit/
│   └── config.toml                # Streamlit 主题
├── scripts/
│   ├── download_dataset.py        # 从 Kaggle 公共 API 断点续传下载（约 450MB zip）
│   └── extract_dataset.py         # 校验并解压 5 个月度 CSV（约 2.43GB）
├── src/
│   ├── config.py                  # 项目路径
│   ├── build_database.py          # CSV → DuckDB：events（原始）+ events_clean（去重）
│   ├── analyze.py                 # 核心 SQL / 指标计算，输出 dashboard_data + metrics.json
│   ├── rfm.py                     # RFM 八分层分类器（含单元测试）
│   ├── make_figures.py            # Matplotlib 编辑风图表：漏斗、cohort、第二单曲线、waffle+哑铃、RFM 气泡、Punch Card
│   └── app.py                     # Streamlit + Plotly 交互看板（5 页）
├── tests/
│   ├── test_rfm.py
│   └── test_artifacts.py          # 校验分层/漏斗/cohort 的口径一致性
├── dashboard_data/                # 提交的聚合结果（约 20 个小 parquet，含第二单时间曲线，不含用户明细）
├── reports/
│   ├── metrics.json               # 所有关键指标
│   ├── findings.md                # 详细分析报告
│   └── figures/                   # 6 张静态图（统一 warm-ivory editorial 主题）
├── launcher/                      # 原生 C# 一键启动器源码与构建脚本（readme2.md）
└── data/                          # .gitignore：不提交原始数据与 DuckDB 文件
```

## 数据来源与清洗

**来源**：Kaggle 数据集 [eCommerce Events History in Cosmetics Shop](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop)，由 REES46 / Open CDP 收集；页面注明免费用于学习、公开作品等，只需注明来源页面和 [REES46 Marketing Platform](https://rees46.com)。

**文件**：`2019-Oct.csv`、`2019-Nov.csv`、`2019-Dec.csv`、`2020-Jan.csv`、`2020-Feb.csv`，解压后约 2.43GB。

**清洗决策**：

| 项目 | 数值 | 处理 |
|---|---:|---|
| 原始行数 | 20,692,840 | 保留在 `events` 表 |
| 完全重复行 | 1,109,098（5.36%） | 从分析表移除；几乎全是 `remove_from_cart` 和 `cart`，`purchase` 仅 905 行 |
| 分析行数 | 19,583,742 | `events_clean`（`SELECT DISTINCT` 全部字段） |
| `user_session` 缺失 | 4,085 行 | 不进入会话漏斗（这些行不含 purchase） |
| `brand` 缺失 | 42.2% | 品牌排名中另列“未标注”；缺失品牌贡献 40.34% 成交额 |
| `category_code` 缺失 | 98.25% | 仅 12 个非空取值，**不用于品类分析** |
| `purchase` 价格 ≤0 | 120 行（含负值，可能来自退货/冲销/调价） | 成交额使用净额，不截断；影响 <0.1% |
| 价格单位 | 页面未标注币种 | 全部使用原始 `price` 数值，不换算币种 |

完整的数据字典和口径见 [reports/findings.md](reports/findings.md)，或在看板的“指标口径”页查看。

## 如何复现

要求：Python 3.11+（本项目使用 3.13）；磁盘预留约 10GB。Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 1) 获取数据（无需 Kaggle 凭证；支持断点续传）
.\.venv\Scripts\python.exe scripts\download_dataset.py
.\.venv\Scripts\python.exe scripts\extract_dataset.py

# 2) 建库 + 计算指标 + 生成静态图
.\.venv\Scripts\python.exe -m src.build_database
.\.venv\Scripts\python.exe -m src.analyze
.\.venv\Scripts\python.exe -m src.make_figures

# 3) 打开看板
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

macOS / Linux 将 `.venv\Scripts\python.exe` 换成 `.venv/bin/python` 即可；脚本内部均使用 `pathlib`，不依赖 Windows 路径。

**只跑看板**：`streamlit run src/app.py` 只读取已提交的 `dashboard_data/*.parquet` 与 `reports/metrics.json`，不需要原始 CSV 与 DuckDB；可把它部署到 Streamlit Community Cloud 等平台。

**测试**：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

当前 8 个测试覆盖 RFM 八分类边界、行为分层是否恰好划分全部用户、复购买家与成交额的加和一致性、漏斗单调性、cohort M0 守恒、第二单累计曲线单调递增且终点为 100% 等。

**首次启动常见问题（Windows）**：如果终端出现 `[WinError 5] 拒绝访问: 'C:\\Users\\<用户名>\\.streamlit'`，这是 Streamlit 首次运行想在该目录写入邮箱凭证但被系统权限拦截。本项目已在 `.streamlit/config.toml` 中设置 `server.showEmailPrompt = false` 跳过首次邮箱提示；请确认从项目根目录启动（这样 Streamlit 才会读取项目配置）：

```powershell
# 在项目根目录（与 README.md 同级）执行
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

成功时终端会显示 `Local URL: http://localhost:8501`，不需要输入邮箱。

### 一键启动器（Windows）

项目根目录（与 `README.md` 同级）已放好原生小启动器 `启动美妆数据看板.exe`（约 15 KB，.NET Framework 4.8，无需临时解压）。双击即可：自动选择空闲端口 → 用项目 `.venv` 启动 Streamlit → 等待健康检查通过 → 打开默认浏览器。**关闭浏览器标签不会停止服务；关闭启动器弹出的控制台窗口（或按 `Ctrl+C`）会停止 Streamlit 并释放端口。** 端口 8501 被占用时会自动顺延到下一个空闲端口，实际地址和控制台日志以窗口显示为准；启动器日志在 `logs/launcher.log`。

exe 位于项目根目录，但被 `.gitignore` 的 `*.exe` 规则忽略，**不随 Git 提交 / 不上传 GitHub**；它依赖本地项目与 `.venv`，不能单独拷走运行。从 GitHub 克隆仓库后，请先按上面的 Python / Streamlit 命令启动，或运行 `launcher\build_exe.ps1` 重新生成本地 exe。源码、行为矩阵、日志位置、注意事项与重新构建方法见 [readme2.md](readme2.md)。

## 口径摘要

- **订单** = 至少包含一次 `purchase` 的 `user_session`；同一会话多个 purchase 事件按数据集说明视为一笔订单。
- **复购用户** = 窗口内 ≥2 个购买会话的买家。
- **30 日复购率**：只纳入首单早于 2020-01-30 的买家（保证有 30 天观察窗）；= 首单后 30 天内再次购买者 / 纳入买家数。
- **月度留存**：按首次购买自然月分组；M0 恒为 100%，空白 = 数据窗口尚未覆盖，不是 0。
- **会话漏斗（严格顺序）**：首次加购 ≥ 首次浏览且首次购买 ≥ 该次加购；不要求同一商品；分母为有浏览的会话。
- **RFM**：R 与 M 按五分位打分（1–5，5 最好）；F 因 78.9% 的买家只有 1 单，改用购买会话数规则打分：1→1、2→2、3–4→3、5–9→4、≥10→5；三个分数均 ≥3 记为“高”。

## 已知局限（诚实声明）

1. **仅 5 个月**：首购可能早于窗口（左删失），后几个 cohort 观察期较短（右删失）；不能直接比较不同 cohort 的长期留存，也不能把月度起伏全归因于运营。
2. **季节/促销混杂**：11 月、12 月、1 月、2 月处于不同促销节点；月度趋势不是自然增长。
3. **字段限制**：无币种、折扣、运费、退货金额、设备、渠道、曝光；不能计算净收入、毛利、ROI 或归因。品牌缺失 42%，`category_code` 缺失 98%。
4. **漏斗路径不是完整归因**：购买会话中只有 45.9% 走完严序三步，很多会话从加购或直接购买开始（可能是用户行为，也可能是日志采集差异）；所以分析把它用作流失诊断，而不是成交归因。
5. **观察性数据，不是因果**：触达节奏与运营建议均需 A/B 测试验证增量。
6. **重复日志**：完全重复行被删除；购买事件受影响很小（原始 127.9 万购买事件中 905 行），保留原始 `events` 表可复算。

## 下一步可以做什么

- **上线看板**：部署到 Streamlit Community Cloud，在 README 顶部加入在线 Demo 链接与截图/GIF。
- **加价值分层**：用 RFM 分数做规则/聚类（K-Means）对比，比较不同分群的稳定性与可解释性。
- **预测第二单**：以首单后 30 天是否复购为标签做基线模型（逻辑回归 / 树模型），输出 lift 与可解释特征，而不是只做描述统计。
- **数据工程化**：把 `download → build → analyze → dashboard` 串成 GitHub Actions（数据更新时重跑；dashboard_data 仍可提交）。
- **实验设计**：针对加购未购和首购后 7/21/30 天两个人群，写一份可执行的 A/B 测试方案（样本量、主指标、护栏指标）。

---

**数据**：REES46 / Open CDP，仅供学习与作品展示。
