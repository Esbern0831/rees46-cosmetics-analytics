# readme2 — 一键启动器（exe）实现说明与整合稿

> 本文档说明项目根目录的一键启动器 `启动美妆数据看板.exe` 的实现、使用方式、注意事项和重新构建方法，方便检阅，也方便按文末的简版段落合并到主 [README.md](README.md) 中。
>
> 当前版本是 **原生 C# 小程序（.NET Framework 4.8）**，约 15 KB；不再使用 PyInstaller，也不需要启动时解压临时目录。

## 1. 交付物在哪里

```text
rees46-cosmetics-analytics\
├── 启动美妆数据看板.exe           ← 已构建好的启动器（15,360 字节，约 15 KiB）
├── README.md
├── readme2.md
├── launcher\
│   ├── Launcher.cs                ← 启动器源码（C#，.NET Framework 4.8）
│   └── build_exe.ps1              ← 用 Windows 自带 csc.exe 重新编译的脚本
├── .streamlit\config.toml         ← 看板主题；showEmailPrompt=false
└── ...
```

- exe 放在**项目根目录**（与 `README.md`、`src`、`.venv` 同级），双击即可启动，方便在 PyCharm 中查看源码和运行看板。
- exe 大小 **15,360 字节（约 15 KiB）**；当前构建 SHA-256：
  `F5401645C3DE838D8DC33193A42A5D81135BA38EE9A15F3E557FED7BBC334216`
- exe 在项目根目录，但 `.gitignore` 中的 `*.exe` 规则会忽略它，**不随 Git 提交、不上传 GitHub**；换电脑或删掉后按第 6 节重新编译即可（只需要 Windows 自带的 .NET Framework 编译器）。
- 启动器运行时利用项目自己的 `.venv\Scripts\python.exe` 和 `.streamlit\config.toml`，所以看板主题、依赖版本完全一致。

## 2. 一键使用

1. 在资源管理器中双击项目根目录的 `启动美妆数据看板.exe`。
2. 立即弹出控制台小窗口，依次显示：
   ```text
   [1/3] 正在启动 Streamlit（端口 8501）…
   [2/3] 服务已就绪。
   [3/3] 已在默认浏览器打开：http://localhost:8501
   ```
   并自动打开默认浏览器。
3. 保持控制台窗口打开；使用结束后**关闭这个控制台窗口**（或在窗口内按 `Ctrl+C`）即可停止 Streamlit 并释放端口。
4. 浏览器标签页可以随时关闭；只要控制台窗口还开着，重新访问终端显示的地址即可再看。

### 行为矩阵（重要）

| 你的动作 | 结果 |
|---|---|
| 双击 exe | 启动 Streamlit → 健康检查就绪 → 自动打开默认浏览器 |
| 关闭浏览器标签/窗口 | **不会**停止 Streamlit 后端，控制台窗口仍保持运行 |
| 关闭控制台窗口（点 X） | 内核 Job Object 终止 Streamlit 子进程，端口释放 |
| 控制台内按 `Ctrl+C` | 优雅停止子进程并退出启动器 |
| 8501 已被占用 | 自动尝试 8501–8600，使用第一个空闲端口；实际地址显示在窗口和日志里 |
| 启动失败 | 控制台显示错误原因 + 日志尾部，并等待按 Enter 关闭窗口 |
| 再次双击 exe（旧窗口还开着） | 旧服务占用原端口时，新实例会自动选下一个空闲端口；日常建议先关旧控制台窗口 |

> 关闭网页不等于关闭后端，这是 Streamlit 的正常行为，也是本启动器有意采用的“显式退出”设计：关闭控制台窗口即彻底退出，不会留下占端口的 `python.exe`。

## 3. 运行时做了什么

完整源码在 [`launcher/Launcher.cs`](launcher/Launcher.cs)，约 450 行 C#，只依赖 .NET Framework 基础类库。流程：

```text
双击 exe（.NET Framework 4.8 小程序，无自解压）
   │
   ├─ 找项目目录：exe 所在目录、或 exe 所在目录/rees46-cosmetics-analytics
   │   必须同时存在 src/app.py 和 .venv/Scripts/python.exe
   │
   ├─ 选端口：从 8501 起用 TcpListener 逐个尝试，选第一个空闲端口（--port 可覆盖）
   │
   ├─ 启动子进程：
   │    .venv/Scripts/python.exe -m streamlit run "<项目>/src/app.py"
   │        --server.port <port> --server.headless true
   │    cwd = 项目根目录
   │    环境变量：
   │      STREAMLIT_SERVER_HEADLESS=true
   │      STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
   │      STREAMLIT_SERVER_SHOW_EMAIL_PROMPT=false
   │      PYTHONUNBUFFERED=1
   │
   ├─ 子进程 stdout/stderr 异步写入 logs/streamlit.log
   ├─ 启动器自身步骤和异常写入 logs/launcher.log
   │
   ├─ 每 0.35 秒 GET http://127.0.0.1:<port>/_stcore/health
   │    60 秒超时；子进程提前退出或超时会打印日志尾部
   │
   ├─ 就绪后：Process.Start("http://localhost:<port>", UseShellExecute=true)
   │
   └─ 主循环等待子进程；Ctrl+C / 关闭窗口时清理子进程
```

### 3.1 为什么改成了原生 C# 小 exe

最初用 PyInstaller `--onefile` 构建过一版约 8.6 MiB 的 Python 启动器。它在可写临时目录下测试通过，但 onefile 启动时要把 VCRUNTIME、Python 运行时等解压到 `%TEMP%`：

- 临时目录被限制/没有权限时，PyInstaller bootloader 会在进入 Python 代码前直接退出，表现可能是**窗口一闪而过或点了没反应**，难以诊断；
- 本机此前还出现过 `C:\Users\<用户名>\.streamlit` 写入被拒绝的情况。

改成原生 C# 小 exe 后：

- 不需要临时解压、不需要 PyInstaller/Python 打包环境，启动更直接；
- 体积从 8.6 MiB 降到约 15 KB；
- 控制台立即可见；启动的任何错误都会打印并写进 `logs/launcher.log`，不会再“没反应”；
- 同样能做端口检测、健康检查、自动开浏览器、Job Object 清理。

### 3.2 项目如何被找到

```csharp
string baseDir = AppDomain.CurrentDomain.BaseDirectory;  // exe 所在目录
string[] candidates = { baseDir, Path.Combine(baseDir, "rees46-cosmetics-analytics") };
// 选中同时有 src/app.py 和 .venv/Scripts/python.exe 的目录
```

因此：

- exe 放在项目根目录（与 `src`、`.venv` 同级）→ 直接找到项目
- 兼容旧布局：exe 放在上一级目录、并保留 `rees46-cosmetics-analytics` 子目录 → 也能找到项目
- 只把 exe 单独拷走 → 弹出“找不到项目”的错误提示（会等待按键，不会闪退）

### 3.3 控制窗口、子进程与 Windows Job Object

- 启动器是普通控制台 exe；这个控制台窗口就是你的“停止按钮”。
- 子进程的标准输入关闭、输出/错误异步重定向到 `logs/streamlit.log`，控制台只显示启动器自己的简洁提示，不会被 Streamlit 日志刷屏。
- C# P/Invoke 调用 `CreateJobObject` + `SetInformationJobObject`（`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`）+ `AssignProcessToJobObject`，把 Streamlit 子进程放进 Job：
  - 即使启动器被强制结束（包括点 X、任务管理器），Job 句柄关闭也会由内核终止子进程，避免残留占用端口；
  - 正常退出时还会 `Kill()` 并等待 5 秒，双保险。
- 按 `Ctrl+C` 会通过 `Console.CancelKeyPress` 捕获，设置 stopRequested 后走同一条清理路径。

### 3.4 端口、健康检查与日志

- **端口选择**：对 8501–8600 逐个尝试 `TcpListener(IPAddress.Loopback, port).Start()`，第一个成功的被采用。
  - 如果 8501 被别的程序（或你手动启动的 Streamlit）占用，exe 会自动使用 8502 或后面的端口；实际地址以窗口/日志为准。
  - 可用 `--port 8512` 强制指定端口（测试用）；若该端口被占用则报错。
- **就绪判断**：只有 `GET /_stcore/health` 返回 HTTP 200 且正文为 `ok` 才打开浏览器；不会在服务未就绪时打开空白页。
- **日志**：
  - `logs/launcher.log`：启动器自己的时间线（启动时间、找到的项目、端口、健康检查、失败堆栈等）
  - `logs/streamlit.log`：Streamlit 子进程输出（追加写入，每次启动有时间戳分隔）
- 两者都在项目根目录的 `logs\` 下，目录已加入 `.gitignore`
- **启动失败**：控制台打印错误原因和 `streamlit.log` 最后 25 行，并停下等待 Enter，窗口不会一闪而过。测试时可加 `--no-pause`。

### 3.5 为什么不在关闭网页时自动停止

浏览器标签只是客户端；Streamlit 后端独立运行。显式关闭控制台更可靠、行为更可预测：

- 关闭标签就停服务，会和“误关标签”“浏览器休眠/断网重连”冲突，容易误杀；
- 用户可能同时开着多个标签或刷新页面；
- 关闭浏览器后，后端保留还方便马上重新打开。

如果以后想要“无活跃连接 N 分钟后自动停止”，可另加 watchdog，但应作为可选功能。当前版本不默认启用。

## 4. 测试参数与已完成的验证

支持以下隐藏测试参数（普通双击不使用）：

| 参数 | 作用 |
|---|---|
| `--port 8513` | 强制指定端口 |
| `--no-browser` | 服务就绪后不自动打开浏览器 |
| `--no-pause` | 启动失败时不等待按键，便于脚本化测试 |

等价的手动测试：

```powershell
# 在项目根目录（与 README.md 同级）执行
.\启动美妆数据看板.exe --no-browser --port 8513
# 另开终端：
curl.exe http://127.0.0.1:8513/_stcore/health
```

已完成的冒烟测试（原生 C# 启动器）：

- `--no-browser --port 8513` → health 返回 `200 ok`；退出后 8513 端口释放，无残留 `streamlit` 子进程。
- `--no-browser`（默认端口 8501）→ health 返回 `200 ok`；退出后 8501 端口释放。
- 控制台中文提示、`logs/launcher.log` 与 `logs/streamlit.log` 均正常生成。
- 打开浏览器分支与无浏览器分支共用同一就绪判断；在自动化环境用 `--no-browser` 避免干扰桌面。

## 5. 注意点与限制

1. **必须保留 `.venv` 和项目目录**：exe 依赖 `rees46-cosmetics-analytics\.venv\Scripts\python.exe`。不要为了清理空间删掉 `.venv`；重建方法见主 README。
2. **不要把它当可分发成品发给别人**：轻量启动器依赖本机项目与 `.venv`。对外展示用静态图表 / README / Streamlit Community Cloud 更合适；这个 exe 是本地效率工具。
3. **运行中不要移动项目文件夹**：Streamlit 正在读取 `src/app.py` 与 `dashboard_data/`，移动会导致热更新/读取失败；先关闭控制台，再移动，并保持 exe 与项目在一起（现在就在项目根目录）。
4. **未签名 exe**：Windows Defender / SmartScreen 首次运行可能提示“Windows 已保护你的电脑”；这是未签名自构建 exe 的常规提示，可选“更多信息 → 仍要运行”。如果不想处理，直接用 PyCharm 终端命令或运行 `src/app.py` 的 Streamlit 命令也可以。
5. **首次双击如果仍然看到窗口闪一下就消失**：
   - 改从 PowerShell 启动看错误：
     ```powershell
     # 在项目根目录执行
     .\启动美妆数据看板.exe --no-browser
     ```
   - 检查 `logs\launcher.log`（启动器自己的错误）和 `logs\streamlit.log`（Streamlit 子进程日志）。
   - 若提示缺少 .NET Framework 4.x：在 Windows 可选功能中确认已启用“.NET Framework 4.8 高级服务”或安装 .NET Framework 4.8。
6. **不要手动占用 8501 端口后还奇怪为什么换了地址**：启动器会自动避开占用并在控制台/日志里打印实际 URL。
7. **`.streamlit/config.toml` 设置**：项目已设 `[server] showEmailPrompt = false` 和 `[browser] gatherUsageStats = false`，规避首次启动写 `C:\Users\<用户名>\.streamlit` 触发 `WinError 5` 的问题；启动器另外通过环境变量再设一遍，双重生效。
8. **控制窗口不是网页的一部分**：关掉浏览器后看板仍在运行；要结束请关控制台窗口。控制台关闭后浏览器刷新显示无法连接，是预期现象。
9. **exe 不上传 GitHub**：`.gitignore` 已忽略 `*.exe`；它依赖本地项目与 `.venv`。从 GitHub 克隆仓库后，请用上面的 Python / Streamlit 命令启动看板，或重新运行 `launcher\build_exe.ps1` 生成本地 exe。

## 6. 重新构建 exe

只需要 Windows 自带的 .NET Framework C# 编译器 `csc.exe`，**不需要安装 Python 包或 PyInstaller**。当前构建环境是 Windows 64 位，`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`（C# 编译器 14.8）。

```powershell
# 在项目根目录（与 README.md 同级）执行
powershell -ExecutionPolicy Bypass -File .\launcher\build_exe.ps1
```

脚本会编译 `launcher\Launcher.cs`，并把 exe 复制到项目根目录的 `.\启动美妆数据看板.exe`。等价命令：

```powershell
& 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /optimize+ /target:exe /codepage:65001 `
  "/out:launcher\dist\StartBeautyDashboard.exe" /r:System.dll launcher\Launcher.cs
Copy-Item .\launcher\dist\StartBeautyDashboard.exe .\启动美妆数据看板.exe -Force
```

构建中间目录 `launcher/dist/` 已被 `.gitignore` 忽略，验证后可删除；`launcher/Launcher.cs` 与 `launcher/build_exe.ps1` 保留在仓库里。

> 旧方案（PyInstaller + Python 启动器）已移除：它需要把运行时解压到 `%TEMP%`，在受限环境中可能出现“点了没反应”。当前 C# 重构版不依赖该机制。

## 7. 合并到主 README 的精简段落（可直接粘贴）

```markdown
## 一键启动（Windows）

项目根目录已放好原生小启动器 `启动美妆数据看板.exe`（约 15 KB，.NET Framework 4.8，需保留项目与 `.venv`；它是本地文件，被 `.gitignore` 忽略，不随 Git 提交）。双击后它会自动：选择空闲端口 → 用项目 `.venv` 启动 Streamlit → 等待健康检查 → 打开浏览器。

- **关闭浏览器标签不会停止服务**；关闭启动器弹出的控制台窗口（或按 `Ctrl+C`）即停止 Streamlit 并释放端口。
- 若 8501 被占用，会自动改用下一个空闲端口；实际地址以控制台输出为准。
- 运行日志：`logs\streamlit.log`（以及 `logs\launcher.log`）。
- 不会写入 `C:\Users\<用户名>\.streamlit`：项目配置与启动器均已关闭邮箱提示和使用统计。
- 启动器源码：`launcher/Launcher.cs`；重新编译：`powershell -ExecutionPolicy Bypass -File .\launcher\build_exe.ps1`。详见 `readme2.md`。
```

## 8. 可选后续改进

- 系统托盘图标（打开看板 / 停止并退出），隐藏控制台窗口
- 无活跃浏览器连接 N 分钟后自动停止（可选，默认关闭）
- 校验已存在实例并复用，而不是再开一个端口
- 添加自定义图标、签名（如果准备分发给别人）
