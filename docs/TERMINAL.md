# 让 Comi 等一条命令跑完 · Terminal companion

在独立桌面版打开「陪伴 → 宿主桥接」，跟踪来源保持「自动」或选择 Terminal（v2.4.0 起下载版可直接选择）。脚本使用 Python 3.8+ 标准库，放在源码的 `tools/` 目录。可以从任意工作目录调用，只要把脚本路径换成绝对路径。

```bash
# macOS，在仓库根目录试跑一次
python3 tools/comi_run.py --label "单元测试" -- python3 -m unittest discover -s tests

# Windows PowerShell
python tools/comi_run.py --label "Tests" -- python -m unittest discover -s tests
```

- `--` 后是一个可执行程序及其参数。标准输入、输出和错误流仍由终端处理。管道和重定向由外层终端处理，Comi 只报告被包装的进程。
- 退出码 0 触发完成，非零触发失败。Ctrl+C 或进程被信号中断时结束跟踪。命令找不到返回 127，无法启动返回 126。桌宠没开时命令也照常执行。
- 每次运行使用独立会话。启动时发一次工作事件，长任务每分钟刷新一次。很快结束的命令可能只看到结果。多任务并行时，等待确认的会话优先。桌宠睡觉或手动表演时，气泡可能延后或被抑制。
- `--label` 可以省略。选填标签会出现在本地事件文件、气泡或系统通知中，最多 80 个字符。脚本不把命令行、工作目录和输出写入事件。
- 如果没收到提醒，请确认脚本和桌宠用的是同一用户和同一个 [事件目录](BRIDGE.md)。

## English

Enable **Companion → Host bridge** in the standalone app and select Automatic or Terminal (Terminal is available in downloads from v2.4.0). Run the examples above with Python 3.8+ from the source directory or use the absolute path from any project.

The program after `--` inherits your terminal streams. Comi tracks that process only. A zero exit code means success, a nonzero code means failure, and interruption ends tracking. A missing executable returns 127 and other launch errors return 126. Your command runs even if Comi is closed.

Each run gets its own session. The script sends a start event, refreshes it every minute, then sends the outcome. Very short tasks may show only the result. The optional `--label` (up to 80 characters) may appear in local events, bubbles and notifications. Command arguments, working directory and output stay out of the event inbox.
