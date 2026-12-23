// Native Windows launcher for the REES46 dashboard.
// Compile with the .NET Framework csc.exe (see launcher/build_exe.ps1).
// No PyInstaller / self-extraction: this small exe directly starts the project's
// .venv Python + Streamlit, waits for the health endpoint, opens the browser,
// and keeps the Streamlit child in a kill-on-close Windows Job Object.

using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

internal static class Launcher
{
    private const string AppName = "REES46 美妆数据看板";
    private const string ProjectDirName = "rees46-cosmetics-analytics";
    private const int DefaultPort = 8501;

    private static volatile bool stopRequested = false;
    private static Process child = null;
    private static StreamWriter streamLog = null;
    private static StreamWriter launcherLog = null;
    private static readonly object logLock = new object();
    private static IntPtr jobHandle = IntPtr.Zero;

    private sealed class Options
    {
        public int Port = 0;
        public bool NoBrowser = false;
        public bool NoPause = false;
    }

    // ------------------------------------------------------------------
    // Job Object P/Invoke (kill child when the controller exits/closes)
    // ------------------------------------------------------------------
    [StructLayout(LayoutKind.Sequential)]
    private struct JOBOBJECT_BASIC_LIMIT_INFORMATION
    {
        public long PerProcessUserTimeLimit;
        public long PerJobUserTimeLimit;
        public uint LimitFlags;
        public UIntPtr MinimumWorkingSetSize;
        public UIntPtr MaximumWorkingSetSize;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass;
        public uint SchedulingClass;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct IO_COUNTERS
    {
        public ulong ReadOperationCount;
        public ulong WriteOperationCount;
        public ulong OtherOperationCount;
        public ulong ReadTransferCount;
        public ulong WriteTransferCount;
        public ulong OtherTransferCount;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    {
        public JOBOBJECT_BASIC_LIMIT_INFORMATION BasicLimitInformation;
        public IO_COUNTERS IoInfo;
        public UIntPtr ProcessMemoryLimit;
        public UIntPtr JobMemoryLimit;
        public UIntPtr PeakProcessMemoryUsed;
        public UIntPtr PeakJobMemoryUsed;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr CreateJobObject(IntPtr lpJobAttributes, string lpName);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool SetInformationJobObject(
        IntPtr hJob, int infoClass, ref JOBOBJECT_EXTENDED_LIMIT_INFORMATION info, uint cb);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool AssignProcessToJobObject(IntPtr hJob, IntPtr hProcess);

    private static void CreateKillOnCloseJob()
    {
        try
        {
            jobHandle = CreateJobObject(IntPtr.Zero, null);
            if (jobHandle == IntPtr.Zero) return;
            JOBOBJECT_EXTENDED_LIMIT_INFORMATION info = new JOBOBJECT_EXTENDED_LIMIT_INFORMATION();
            info.BasicLimitInformation.LimitFlags = 0x2000; // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            uint size = (uint)Marshal.SizeOf(typeof(JOBOBJECT_EXTENDED_LIMIT_INFORMATION));
            if (!SetInformationJobObject(jobHandle, 9, ref info, size))
            {
                jobHandle = IntPtr.Zero;
            }
        }
        catch (Exception)
        {
            jobHandle = IntPtr.Zero;
        }
    }

    private static void AssignChildToJob(Process process)
    {
        if (jobHandle == IntPtr.Zero || process == null) return;
        try
        {
            AssignProcessToJobObject(jobHandle, process.Handle);
        }
        catch (Exception)
        {
            // The explicit terminate in StopChild still handles normal exits.
        }
    }

    // ------------------------------------------------------------------
    // Logging
    // ------------------------------------------------------------------
    private static void WriteLauncher(string message)
    {
        string line = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + message;
        lock (logLock)
        {
            if (launcherLog != null)
            {
                try { launcherLog.WriteLine(line); } catch (Exception) { }
            }
        }
    }

    private static void WriteStream(string line)
    {
        lock (logLock)
        {
            if (streamLog != null)
            {
                try { streamLog.WriteLine(line); } catch (Exception) { }
            }
        }
    }

    private static string ReadTail(string path, int lineCount)
    {
        try
        {
            using (FileStream fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
            using (StreamReader reader = new StreamReader(fs, Encoding.UTF8))
            {
                string[] lines = reader.ReadToEnd().Replace("\r\n", "\n").Split('\n');
                int start = Math.Max(0, lines.Length - lineCount);
                StringBuilder builder = new StringBuilder();
                for (int i = start; i < lines.Length; i++)
                {
                    builder.AppendLine(lines[i]);
                }
                return builder.ToString();
            }
        }
        catch (Exception)
        {
            return "(无法读取日志)";
        }
    }

    // ------------------------------------------------------------------
    // Helpers
    // ------------------------------------------------------------------
    private static string FindProjectDir()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
        string[] candidates = new string[]
        {
            baseDir,
            Path.Combine(baseDir, ProjectDirName)
        };
        foreach (string candidate in candidates)
        {
            if (File.Exists(Path.Combine(candidate, "src", "app.py")) &&
                File.Exists(Path.Combine(candidate, ".venv", "Scripts", "python.exe")))
            {
                return candidate;
            }
        }
        throw new DirectoryNotFoundException(
            "找不到 " + ProjectDirName + " 项目或它的 .venv。\n" +
            "已查找: " + baseDir + " 以及 " + Path.Combine(baseDir, ProjectDirName) + "\n" +
            "请把本程序放在项目根目录（与 README.md、src、.venv 同级）。");
    }

    private static bool PortIsFree(int port)
    {
        TcpListener listener = null;
        try
        {
            listener = new TcpListener(IPAddress.Loopback, port);
            listener.Start();
            return true;
        }
        catch (SocketException)
        {
            return false;
        }
        finally
        {
            if (listener != null)
            {
                try { listener.Stop(); } catch (Exception) { }
            }
        }
    }

    private static int FindFreePort(int start)
    {
        for (int port = start; port < start + 100; port++)
        {
            if (PortIsFree(port)) return port;
        }
        throw new InvalidOperationException(string.Format("{0}–{1} 端口都被占用，无法启动看板。", start, start + 99));
    }

    private static bool HealthOk(int port)
    {
        HttpWebRequest request = null;
        try
        {
            request = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + port + "/_stcore/health");
            request.Proxy = null;
            request.Timeout = 1000;
            request.ReadWriteTimeout = 1000;
            request.KeepAlive = false;
            using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
            using (StreamReader reader = new StreamReader(response.GetResponseStream(), Encoding.UTF8))
            {
                return response.StatusCode == HttpStatusCode.OK && reader.ReadToEnd().Trim() == "ok";
            }
        }
        catch (Exception)
        {
            return false;
        }
    }

    private static string Quote(string value)
    {
        return "\"" + value.Replace("\"", "\\\"") + "\"";
    }

    private static void StopChild()
    {
        if (child == null) return;
        try
        {
            if (!child.HasExited)
            {
                child.Kill();
                child.WaitForExit(5000);
            }
        }
        catch (Exception) { }
        try { child.Dispose(); } catch (Exception) { }
        child = null;
    }

    private static Options ParseArgs(string[] args)
    {
        Options options = new Options();
        for (int i = 0; i < args.Length; i++)
        {
            string arg = args[i];
            if (arg == "--no-browser") options.NoBrowser = true;
            else if (arg == "--no-pause") options.NoPause = true;
            else if (arg == "--port" && i + 1 < args.Length)
            {
                int port;
                if (int.TryParse(args[i + 1], out port)) options.Port = port;
                i++;
            }
            else if (arg.StartsWith("--port="))
            {
                int port;
                if (int.TryParse(arg.Substring(7), out port)) options.Port = port;
            }
        }
        return options;
    }

    // ------------------------------------------------------------------
    // Main flow
    // ------------------------------------------------------------------
    private static int Run(Options options)
    {
        string project = FindProjectDir();
        string pythonExe = Path.Combine(project, ".venv", "Scripts", "python.exe");
        string appPath = Path.Combine(project, "src", "app.py");
        string logDir = Path.Combine(project, "logs");
        Directory.CreateDirectory(logDir);
        string streamLogPath = Path.Combine(logDir, "streamlit.log");
        string launcherLogPath = Path.Combine(logDir, "launcher.log");

        launcherLog = new StreamWriter(launcherLogPath, true, new UTF8Encoding(false));
        launcherLog.AutoFlush = true;
        WriteLauncher("===== launcher start =====");

        try { Console.OutputEncoding = Encoding.UTF8; } catch (Exception) { }
        try { Console.Title = AppName + " · 关闭本窗口将停止服务"; } catch (Exception) { }

        int port = options.Port > 0 ? options.Port : FindFreePort(DefaultPort);
        if (options.Port > 0 && !PortIsFree(port))
        {
            throw new InvalidOperationException("端口 " + port + " 已被占用，请换一个 --port 或不要指定 --port。");
        }
        WriteLauncher("project=" + project + " port=" + port);

        streamLog = new StreamWriter(streamLogPath, true, new UTF8Encoding(false));
        streamLog.AutoFlush = true;
        WriteStream("");
        WriteStream("===== " + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " launcher start (port " + port + ") =====");

        ProcessStartInfo startInfo = new ProcessStartInfo();
        startInfo.FileName = pythonExe;
        startInfo.Arguments = "-m streamlit run " + Quote(appPath) +
                              " --server.port " + port + " --server.headless true";
        startInfo.WorkingDirectory = project;
        startInfo.UseShellExecute = false;
        startInfo.CreateNoWindow = false;
        startInfo.RedirectStandardInput = false;
        startInfo.RedirectStandardOutput = true;
        startInfo.RedirectStandardError = true;
        startInfo.StandardOutputEncoding = Encoding.UTF8;
        startInfo.StandardErrorEncoding = Encoding.UTF8;
        startInfo.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
        startInfo.EnvironmentVariables["STREAMLIT_SERVER_HEADLESS"] = "true";
        startInfo.EnvironmentVariables["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false";
        startInfo.EnvironmentVariables["STREAMLIT_SERVER_SHOW_EMAIL_PROMPT"] = "false";

        Console.WriteLine("[1/3] 正在启动 Streamlit（端口 " + port + "）…");
        Process process = new Process();
        process.StartInfo = startInfo;
        process.OutputDataReceived += delegate(object sender, DataReceivedEventArgs e)
        {
            if (e.Data != null) WriteStream(e.Data);
        };
        process.ErrorDataReceived += delegate(object sender, DataReceivedEventArgs e)
        {
            if (e.Data != null) WriteStream(e.Data);
        };
        process.Start();
        child = process;
        CreateKillOnCloseJob();
        AssignChildToJob(process);
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();

        Console.CancelKeyPress += delegate(object sender, ConsoleCancelEventArgs e)
        {
            e.Cancel = true;
            stopRequested = true;
        };

        string url = "http://localhost:" + port;
        try
        {
            Stopwatch watch = Stopwatch.StartNew();
            bool ready = false;
            while (watch.Elapsed.TotalSeconds < 60.0)
            {
                if (process.HasExited)
                {
                    throw new InvalidOperationException(
                        "Streamlit 启动失败（退出码 " + process.ExitCode + "）。\n日志：" + streamLogPath +
                        "\n\n" + ReadTail(streamLogPath, 25));
                }
                if (HealthOk(port))
                {
                    ready = true;
                    break;
                }
                Thread.Sleep(350);
            }
            if (!ready)
            {
                throw new TimeoutException("等待 Streamlit 就绪超时（60 秒）。\n日志：" + streamLogPath +
                                           "\n\n" + ReadTail(streamLogPath, 25));
            }
            WriteLauncher("health ok at " + url);

            Console.WriteLine("[2/3] 服务已就绪。");
            if (!options.NoBrowser)
            {
                try
                {
                    ProcessStartInfo browser = new ProcessStartInfo();
                    browser.FileName = url;
                    browser.UseShellExecute = true;
                    Process.Start(browser);
                    Console.WriteLine("[3/3] 已在默认浏览器打开：" + url);
                }
                catch (Exception ex)
                {
                    Console.WriteLine("[3/3] 无法自动打开浏览器（" + ex.Message + "），请手动访问：" + url);
                }
            }
            else
            {
                Console.WriteLine("[3/3] 跳过打开浏览器。请访问：" + url);
            }

            Console.WriteLine();
            Console.WriteLine("================================================================");
            Console.WriteLine("  " + AppName + " 已启动");
            Console.WriteLine("  地址：" + url);
            Console.WriteLine("  若浏览器没有自动打开，请复制上面的地址到浏览器。");
            Console.WriteLine("  保持本窗口打开；关闭本窗口或按 Ctrl+C 将停止看板服务。");
            Console.WriteLine("  关闭浏览器标签页不会停止服务（这是正常现象）。");
            Console.WriteLine("================================================================");
            Console.WriteLine("  运行日志：" + streamLogPath);
            Console.WriteLine();

            while (!process.HasExited && !stopRequested)
            {
                Thread.Sleep(500);
            }
            if (stopRequested)
            {
                Console.WriteLine();
                Console.WriteLine("收到停止指令，正在关闭 Streamlit …");
                return 0;
            }
            int exitCode = process.ExitCode;
            WriteLauncher("streamlit exited with code " + exitCode);
            Console.WriteLine("Streamlit 已退出（退出码 " + exitCode + "）。日志：" + streamLogPath);
            Console.WriteLine(ReadTail(streamLogPath, 25));
            return 1;
        }
        finally
        {
            StopChild();
        }
    }

    [STAThread]
    private static int Main(string[] args)
    {
        Options options = ParseArgs(args);
        try
        {
            return Run(options);
        }
        catch (Exception ex)
        {
            try
            {
                Console.WriteLine();
                Console.WriteLine("================================================================");
                Console.WriteLine("启动失败：");
                Console.WriteLine(ex.Message);
                Console.WriteLine("================================================================");
            }
            catch (Exception) { }
            WriteLauncher("FAILED: " + ex.ToString());
            try { if (launcherLog != null) launcherLog.Flush(); } catch (Exception) { }
            if (!options.NoPause)
            {
                try
                {
                    Console.WriteLine("按 Enter 键关闭窗口…");
                    Console.ReadLine();
                }
                catch (Exception) { }
            }
            return 1;
        }
        finally
        {
            try { if (launcherLog != null) launcherLog.Dispose(); } catch (Exception) { }
            try { if (streamLog != null) streamLog.Dispose(); } catch (Exception) { }
        }
    }
}
