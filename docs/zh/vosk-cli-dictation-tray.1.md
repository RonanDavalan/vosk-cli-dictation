% VOSK-CLI-DICTATION-TRAY(1) vosk-cli-dictation | 用户命令
% Ronan Davalan
% 2026-11-12

# 名称

vosk-cli-dictation-tray - 用于 vosk-cli-dictation 的通知区域麦克风图标。

# 概要

**vosk-cli-dictation-tray** [**\--socket** *路径*] [**\--dictation-command** *命令*]

**vosk-cli-dictation-tray** **\--version**

# 描述

**vosk-cli-dictation-tray** 在桌面通知区域显示一个麦克风图标（KDE Plasma 原生支持；GNOME 需要安装 "AppIndicator and KStatusNotifierItem Support" 扩展），并通过其控制套接字驱动正在运行的 **vosk-cli-dictation** 会话。它是一个独立的程序：听写程序不需要它，它只需要套接字。它每秒向会话请求 `info` 四次；如果套接字不存在，则表示没有正在运行的听写。菜单标签会跟随正在运行的听写的语言，或者如果没有正在运行的听写，则跟随会话的语言，这些语言信息都来自与听写程序相同的 gettext 目录。

如果没有通知区域，它会显示一个桌面通知，解释如何启用通知区域，然后继续运行。如果通知区域之后出现，图标就会显示。每个进程只有一个图标运行。

# 选项

**\--socket** *路径*
:   要控制的控制套接字。默认值：`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`，即当前用户自己的听写。

**--dictation-command** *命令*
:   用于启动听写的命令，格式类似于 shell 命令行的参数。默认值为环境变量 `VOSK_CLI_DICTATION_COMMAND`，然后是 `PATH` 中的 **vosk-cli-dictation**，最后是 Git 检出的本地副本。

**\--version**
:   打印版本信息并退出。

# 状态

颜色和形状能够传达信息，因此图标的设计应兼顾颜色和形状，以确保即使是色盲用户也能清晰地识别。

红色麦克风，带有声波。
:   `DICTÉE`: 麦克风已开启，正在录制声音。

橙色麦克风
:   `ÉCOUTE`: 麦克风已开启，听写已关闭，正在等待唤醒词。

蓝色麦克风，在弯月之下。
:   `VEILLE`: 麦克风已松开。

绿色边框的麦克风
:   当前未进行听写。

单击左键会在没有听写时启动听写，如果已在运行听写，则会停止它。 提示框会重复显示状态栏，并在模型加载时显示“正在加载模型…”字样。

# 菜单

右键菜单，顺序如下：

1.  状态栏：状态、语言、引擎；
2.  开启或关闭听写；进入或退出深度休眠；完成并复制文本；取消会话；
3.  **语言**：跟随系统设置，或选择法语、英语、德语、西班牙语、中文；如果未安装对应语言的模型，则显示“需下载”；
4.  **模型**：选择轻量版或完整版；如果模型缺失，则显示其大小，选择后将开始下载，并在下载完成后显示通知；
5.  **精修**：*无*，以及 Whisper 模型的大小，每个模型都标有 `GPU` 或 `CPU`；如果 `faster-whisper` 缺失，则显示灰色并说明原因；首次使用某个模型大小时，将下载其权重，并在开始和结束时显示通知。 **校正**：在听写开始宣布选项之前，显示灰色并说明原因；
6.  恢复到默认配置（放弃已记住的选择）；
7.  激活听写或退出听写（独立于任何终端运行）；登录时自动启动图标；退出图标。

模型加载时，会使某些选项变灰，表示这些选项当前不可用。

# 文件

`~/.local/state/vosk-cli-dictation/instance.log`
:   从图标启动的听写功能输出，以及由此启动的模型下载。

`~/.config/autostart/vosk-cli-dictation-tray.desktop`
:   XDG 自动启动条目，用于“登录时启动图标”功能（当未选中时，显示为 `Hidden=true`）。

`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`
:   听写功能的控制接口。

# 参见

vosk-cli-dictation (听写)

# 已知问题

向项目的缺陷跟踪器报告问题：
*https://github.com/RonanDavalan/vosk-cli-dictation/issues*

# 作者

Ronan Davalan，以及在CONTRIBUTORS.md中列出的贡献者。
