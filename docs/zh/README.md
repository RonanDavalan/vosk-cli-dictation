# Vosk-CLI-Dictation

<p align="center">
  <a href="https://github.com/RonanDavalan/vosk-cli-dictation/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <a href="#"><img src="https://img.shields.io/badge/Version-v0.6.1--beta-yellow.svg" alt="Version: v0.6.1-beta"></a>
  <a href="#"><img src="https://img.shields.io/badge/python-3.12+-blue.svg" alt="Python 3.12+"></a>
  <a href="#"><img src="https://img.shields.io/badge/Linux-Debian_%C2%B7_Fedora_%C2%B7_openSUSE_%C2%B7_Arch-blue.svg" alt="Native packages for Debian, Fedora, openSUSE and Arch Linux"></a>
  <a href="#"><img src="https://img.shields.io/badge/Contributions-Welcome-brightgreen.svg" alt="Contributions Welcome"></a>
</p>

[English](../../README.md) | [Français](../fr/README.md) | [Deutsch](../de/README.md) | [Español](../es/README.md) | **中文**

<p align="center">
  <a href="https://vosk.davalan.fr/"><strong>访问官方网站，了解全部功能！</strong></a>
</p>

<p align="center">
  <a href="https://vosk.davalan.fr/"><strong>▶ 在网站首页观看演示视频</strong></a>
</p>

一款功能强大、可自定义的 Linux 命令行听写工具，基于 Vosk 引擎。把语音直接变成终端里的文字，并让它出现在任何应用程序中。

---

## 为什么做这个项目？

这个工具源于一个需求：在 GNU/Linux 上要有一个可靠的、在本机运行的听写系统，让用户完全掌控自己的数据和软件的行为。与基于云的方案不同，它 **100% 离线** 运行，保护您的隐私。

## 主要特性

*   **全系统集成：** 向任何当前活动的应用听写（终端、浏览器、代码编辑器等）。
*   **多语言支持：** 开箱即用支持**英语**、**法语**、**德语**、**西班牙语**和**中文**（普通话，字符之间不加空格）。
*   **通用控制：** 运行中的会话通过私有 Unix 套接字控制，把同一条命令绑定到桌面快捷键（`vosk-cli-dictation --toggle`、`--sleep`、`--status`），在任何桌面上都能控制它，原生 Wayland 也包括在内。`pynput` 全局热键作为尽力而为的便利功能保留：在 Wayland 下只能到达 XWayland 窗口，到不了原生 Wayland 窗口。
*   **完全可定制：** 在一个简单的 `config.yaml` 文件中配置界面颜色、快捷键、语音口令、各语言的排版规则和识别别名。
*   **完整标点：** 用自然的语音口令听写一整套标点。
*   **私密、离线：** 完全在您的机器上运行。语音数据不会离开您的电脑。

> [!NOTE]
>
> **支持 X11 和 Wayland。** 文字的注入方式是复制到剪贴板后模拟粘贴。在 Wayland 下使用 `wtype` 和 `wl-clipboard`，缺少时回退到 `ydotool`（需要 `ydotoold` 守护进程以及对 `/dev/uinput` 的访问，通常通过 `input` 组：`sudo usermod -aG input $USER`，然后注销并重新登录）。在 X11 下使用 `xdotool`。当前会话类型必须至少安装一种后端；`vosk-cli-dictation --diagnose` 会报告哪些可用。
>
> **全局快捷键。** `pynput` 监听 X 服务器：在 Wayland 下它只能看到经 XWayland 运行的窗口（许多 Electron 和旧应用）的按键，看不到获得焦点的原生 Wayland 窗口。它也不会拦截事件——组合键同样会到达焦点窗口，因此在终端中按下它会插入转义序列（例如 **Alt+S** 会插入 `^[s`）。要在任何地方都能控制，请把桌面自带的快捷键设置绑定到控制子命令（`vosk-cli-dictation --toggle`、`--finalize`、`--sleep-toggle`）。见下文*控制运行中的会话*。在 Debian 上，`ydotool` 在 `trixie-backports` 中打包，不在 stable 里。

## 快速开始

### 安装原生软件包（推荐）

从[下载页面](https://vosk.davalan.fr/)安装为您的发行版构建的软件包——无需手动设置，也不用自己创建虚拟环境：

```bash
# Debian 12+ and derivatives (Ubuntu 24.04+, Mint 22+...)
sudo apt install ./vosk-cli-dictation_0.6.1~beta_all.deb

# Fedora
sudo dnf install ./vosk-cli-dictation-0.6.1~beta-1.fc44.noarch.rpm

# openSUSE (Leap)
sudo zypper install ./vosk-cli-dictation-0.6.1~beta-1.leap160.noarch.rpm

# Arch Linux
sudo pacman -U ./vosk-cli-dictation-0.6.1_beta-1-any.pkg.tar.zst
```

软件包首次配置时会建立一个私有虚拟环境并在其中安装 Vosk 引擎（这一步需要网络）。

然后下载一个语音模型并开始听写：

```bash
vosk-cli-dictation --download-model zh   # also: en, fr, de, es
vosk-cli-dictation -l zh
```

加上 `--model-size big` 可下载完整模型（`vosk-cli-dictation --download-model zh --model-size big`）：视语言为 1.3 到 1.9 GB，解压时大约需要三倍的可用磁盘空间。

如果启动时没有安装任何模型，工具会交互式地提议下载。缺少某个模型只会报告，只要有一种语言能加载就不算致命错误。下载的模型用 SHA256 校验，存放在 `~/.local/share/vosk-models/`。

软件包会拉取 `xdotool`（X11）或 `ydotool`（Wayland 回退）来注入文字。要用原生 Wayland，请再用发行版的包管理器安装首选后端（Debian 示例）：

```bash
sudo apt install wtype wl-clipboard
```

`ydotool` 需要您的用户在 `input` 组中（`sudo usermod -aG input $USER`，然后注销并重新登录）；`xdotool` 和 `wtype` 不需要。运行 `vosk-cli-dictation --diagnose` 查看可用的后端、音频输入和剪贴板访问。

> [!NOTE]
> 如果 `apt` 打印沙箱 / `_apt` 权限警告，那是因为 `.deb` 位于您的主目录下，`_apt` 用户读不到。先复制到 `/tmp/` 再从那里安装即可。两种情况安装都会成功。

### 从源代码安装（用于开发）

这种方式直接从 git 检出运行代码。下面的系统软件包名是 Debian 的；在 Fedora、openSUSE 或 Arch 上请用包管理器安装对应的软件包。

```bash
sudo apt-get update && sudo apt-get install python3-pip python3-venv portaudio19-dev gettext xdotool pulseaudio-utils
# Wayland, optional: sudo apt-get install wtype wl-clipboard ydotool

git clone https://github.com/RonanDavalan/vosk-cli-dictation.git
cd vosk-cli-dictation
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

下载一个模型并运行脚本：

```bash
python3 src/main.py --download-model zh   # also: en, fr, de, es
python3 src/main.py -l zh                 # default language comes from config.yaml
python3 src/main.py --diagnose            # check the environment without starting a session
```

这样下载的模型同样放在 `~/.local/share/vosk-models/`。作为后备，直接放在项目 `vosk-model/` 目录里的模型文件夹（例如 `vosk-model-small-cn-0.22`）也会被识别。

每个用户同一时间只运行一个会话；第二次启动会被拒绝，并提示您使用 `--status`。

### 小技巧：创建快速启动命令（可选）

为了方便使用，可以在 shell 配置文件（例如 `~/.bashrc` 或 `~/.zshrc`）中加一个函数。

1.  打开配置文件：`nano ~/.bashrc`
2.  在末尾添加以下几行。**请把 `/path/to/your/vosk-cli-dictation` 换成项目目录的实际绝对路径。**

    ```bash
    # Defines a 'vosk' command to launch the dictation script easily.
    vosk() {
        # Check if the project directory exists
        if [ -d "/path/to/your/vosk-cli-dictation" ]; then
            cd "/path/to/your/vosk-cli-dictation" && \
            source venv/bin/activate && \
            python3 src/main.py "$@" && \
            deactivate
        else
            echo "Error: Project directory not found at /path/to/your/vosk-cli-dictation"
        fi
    }
    ```

3.  执行 `source ~/.bashrc` 或打开新终端使改动生效。
4.  现在可以在任何地方输入 `vosk` 或 `vosk -l zh` 启动应用。

## 使用与配置

### 语言选择

语音模型按以下优先级选择：

1.  **命令行参数（最高优先级）：** 用 `-l en`、`-l fr`、`-l de`、`-l es` 或 `-l zh` 为本次会话指定语言。
2.  **记住的选择：** 会话运行时选择的语言或模型（`set-lang`、`set-model`，见下文）保存在 `~/.local/state/vosk-cli-dictation/selection.yaml`，下次启动沿用。
3.  **`config.yaml` 中的 `default_model`：** 语言代码，或 `system`（出厂值，缺少该键时也使用）——当会话语言（`LC_ALL`、`LC_MESSAGES`，然后 `LANG`）安装了对应模型时跟随它，否则用英语。

### 语音口令

每种语言有一个由两个词组成的**唤醒词**和**停止词**（英语出厂值：`start dictation` / `stop dictation`）。用两个词而不是一个词，是为了让普通句子不会误触发。说唤醒词开始听写，说停止词结束并复制结果。连续说两遍某个口令（`stop dictation stop dictation`）会把它原样输入而不是触发。如果听到了停止词但识别置信度偏低，它会被吞掉而不是输入到您的文档里——请再说一次，或用 `--finalize`。口令可在 `language_settings.<lang>.voice_commands` 中按语言配置。

### 中文

中文（普通话，简体字）使用 Vosk 中文模型（Apache 2.0）：轻量模型 44 MB，完整模型 1.4 GB。说 `开始 输入` 开始，说 `停止 输入` 结束；`config.yaml` 中的空格用来分开模型词表中的两个词。文字输入时汉字之间没有空格，使用全角标点：`逗号` ，、`句号` 。、`问号` ？、`感叹号` ！、`冒号` ：、`分号` ；、`换行`（另起一行），其他口令见 `config.yaml` 的 `language_settings.zh.punctuation`。标点口令有时会被听成同音词（例如把 `问号` 听成 `问好`），停顿之后单独说时更常见。测试使用的是合成语音。

### 触发模式

`interaction.mode`（默认 `toggle`，与早期版本相同）决定会话如何开始和结束：一个动作开始，另一个动作停止。另有两种模式：`maintenue`（按住说话——只要按住 `hotkeys.push_to_talk` 就持续听写）和 `silence`（按一次开始；识别到一个词之后，经过 `interaction.silence_timeout_ms` 没有解码输出，会话自动停止并复制）。语音停止词和 `--finalize`/`--cancel` 在所有模式下都作为保险保持有效。完整说明见 [`docs/zh/configuration.md`](configuration.md#interaction)。

### 控制运行中的会话

会话在 `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`（权限 `0600`）打开一个私有 Unix 套接字。带控制参数运行**同一条命令**会连接到它，执行操作、打印状态后退出：

```bash
vosk-cli-dictation --status          # -> OK ÉCOUTE
vosk-cli-dictation --info            # -> OK {"state":"ÉCOUTE","lang":"fr",…}  (full state, one JSON line)
vosk-cli-dictation --toggle          # start/stop dictation
vosk-cli-dictation --sleep-toggle    # enter/leave sleep mode (releases the microphone)
vosk-cli-dictation --finalize        # stop and copy the accumulated text
vosk-cli-dictation --stop            # shut the session down
```

把这些命令绑定到桌面的键盘快捷键设置（KDE、GNOME、Sway、labwc……），就能得到处处有效的全局控制，包括 `pynput` 看不到的原生 Wayland 窗口。`hotkeys` 部分中的 `pynput` 热键也是尽力而为的便利功能——在 Wayland 下只对 XWayland 窗口有效。

### 不重启即可切换语言和模型

运行中的会话无需重启就能切换语言或模型，已经输入的文字保留。用两个请求完成：`set-lang fr|en|de|es|zh|system` 和 `set-model <模型文件夹>`（`--info` 打印的 `models` 列表中的文件夹名）。新模型在后台加载，期间当前模型继续工作，在两句话之间替换；加载失败时保留当前模型，`--info` 的 `last_error` 说明原因。选择记录在 `selection.yaml`（见语言选择）。请求直接写入套接字，任何能向 Unix 套接字写一行的工具都可以，这里用 `socat`：

```bash
printf 'set-lang en\n' | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/vosk-cli-dictation.sock   # -> OK ÉCOUTE
vosk-cli-dictation --info            # lang, model, models, loading, last_error…
```

错误：`ERR bad-argument`（未知参数）、`ERR no-model`（没有为该请求安装模型）、`ERR busy`（仍有模型在加载）。第三个不带参数的请求 `reset-selection` 忘记记住的选择，回到 `config.yaml` 或系统语言给出的设置。

### 用 Whisper 精修每句话（可选）

说话时仍由 Vosk 断句并显示文字。开启精修后，每句结束时它的音频还会交给 `faster-whisper`，其结果（含大小写和标点）在输入前替换 Vosk 的文字。口令（停止、唤醒）从不精修；各句按说出的顺序输入；如果 Whisper 在一句结束后超过 `refine.timeout_ms`（2000 毫秒）仍未返回，或返回的内容不可用，就输入 Vosk 的文字。`vosk-cli-dictation --status`（第二行）、`--diagnose` 和 `--info` 会统计这类回退。`refine.engine` 为出厂值 `none` 时一切不变。

**前提：** 听写所用的 Python 环境中有 `faster-whisper`：与主包同版本的可选包 `vosk-cli-dictation-whisper` 会安装它（`sudo apt install ./vosk-cli-dictation-whisper_0.6.1~beta_all.deb`；Fedora、openSUSE 和 Arch 上是带 `-whisper` 的同名文件），从 Git 检出时用 `pip install faster-whisper`。缺少时图标菜单把该项置灰并说明原因，`--diagnose` 也会指出。权重在首次使用时下载到 `~/.local/share/vosk-cli-dictation/whisper-models`（`tiny` 约 75 MB，`large-v3-turbo` 约 1.6 GB）；图标会通知首次下载，期间输入 Vosk 的文字。

```yaml
refine:
  engine: whisper      # none (factory value) | whisper
  model: auto          # auto | tiny | base | small | medium | large-v3-turbo
  device: auto         # auto | cpu | cuda
  compute_type: auto   # auto: float16 on cuda, int8 on cpu
  timeout_ms: 2000
```

*   **使用显卡（NVIDIA）：** CTranslate2 需要 CUDA 12 库 `libcublas.so.12`（Debian 和 Ubuntu：`sudo apt install libcublas12 libcublaslt12`）。`device: auto` 在检测到显卡且库可加载时使用显卡；有卡无库时回退到处理器，听写会打印解决办法；此时 `device: cuda` 会被拒绝并给出同样的办法。`--diagnose` 显示选定的硬件和库的状态。`model: auto` 给出 `large-v3-turbo`，这是每句 95 百分位延迟仍低于 500 毫秒的最大规格（RTX 3060 上约 310 毫秒）。
*   **使用处理器：** 没有哪种规格能在每句 500 毫秒内完成（`tiny` 在 Raspberry Pi 4 上 95 百分位需 3.4 秒，在 8 核 x86 上需 1.3 秒），而且 `tiny` 和 `base` 会把法语文字改坏。因此 `model: auto` 在处理器上不做精修；请在 `config.yaml` 或图标菜单中手动选规格，并相应提高 `timeout_ms`。给 Vosk 保留一个核心。
*   **效果预期：** 在项目的合成语音测试上（它用于比较引擎，不代表真实准确率），Vosk 轻量模型配 `large-v3-turbo` 时法语词错误率从 15.4 % 降到 12.0 %；用 Vosk 完整模型时词并没有更准（10.1 % 对 12.2 %），精修主要补上大小写和标点。

运行中的会话可以从图标菜单或套接字不重启地更改精修设置：`set-refine whisper:small` 或 `set-refine none`。规格在后台加载，期间输入 Vosk 的文字；选择记录在 `selection.yaml`（键 `refine`），`reset-selection` 回到配置文件设置。错误：`ERR bad-argument`（未知规格）、`ERR busy`（正在加载）、`ERR unsupported`（缺少 `faster-whisper`）。`--info` 给出 `refine`、`refine_options`、`refine_reason`、`device`、`refine_download` 和 `refine_stats`（`done`、`timeout`、`error`、`rejected`、`skipped`、`mean_ms`）。

### 手动命令

脚本在终端中运行时，也可以输入以下命令并按回车：

*   `/cancel`：停止当前录音会话，不输出文字。
*   `/delete-word`：删除最后输入的词。
*   `/nl`：插入新行（模拟按下回车键）。

### 通知区域图标（可选）

`vosk-cli-dictation-tray` 是一个独立程序（Python 和 PySide6），在通知区域显示一个麦克风，并通过控制套接字操作运行中的会话。听写本身从不需要它，没有它也照常运行。颜色和形状共同表示状态，因此色觉障碍用户也能分辨：

*   **带声波的红色麦克风**：`DICTÉE`，正在输入语音；
*   **橙色麦克风**：`ÉCOUTE`，麦克风开启、听写关闭，等待唤醒词；
*   **新月下的蓝色麦克风**：`VEILLE`，麦克风已释放；
*   **绿色轮廓麦克风**：没有听写在运行；单击即启动。

左键单击在听写未运行时启动它，否则切换开关。右键菜单可以开启或停止听写、休眠或唤醒、结束并复制文字、取消会话，还可以选择语言（跟随系统或五种语言之一；没有模型的语言标为“需下载”）、模型（轻量或完整，缺少时显示大小；从菜单开始下载，完成时发通知）、Whisper 精修（安装了 `faster-whisper` 时提供，否则置灰并说明原因；首次使用某规格会下载权重，开始和结束时发通知）和纠错（置灰并说明原因，直到运行中的听写声明支持），然后是“恢复为配置文件的设置”、启动或退出语音听写、“登录时启动图标”（一个 XDG Autostart 条目）和退出图标。从图标启动的听写与任何终端分离运行，输出写入 `~/.local/state/vosk-cli-dictation/instance.log`。在没有通知区域的桌面上（GNOME 未装扩展），图标会用一条桌面通知说明如何启用 “AppIndicator and KStatusNotifierItem Support”；上面的控制子命令照常可用。

<p align="center">
  <img src="../../assets/images/menu-icone-zh.png" alt="通知区域图标的右键菜单：听写状态、语言、模型、Whisper 精修、结束并复制文字。" width="560">
</p>

使用原生软件包时，图标是与主包同版本的第二个软件包：

```bash
# Debian 12+, Ubuntu 24.04+, Mint 22+...
sudo apt install ./vosk-cli-dictation-tray_0.6.1~beta_all.deb
# Fedora
sudo dnf install ./vosk-cli-dictation-tray-0.6.1~beta-1.fc44.noarch.rpm
# openSUSE Leap
sudo zypper install ./vosk-cli-dictation-tray-0.6.1~beta-1.leap160.noarch.rpm
# Arch Linux
sudo pacman -U ./vosk-cli-dictation-tray-0.6.1_beta-1-any.pkg.tar.zst
```

它的图形库 PySide6 在首次配置时用 `pip` 装入一个私有虚拟环境（只在这时需要网络）；软件包还会添加菜单项和系统级登录启动项（在菜单中取消勾选“登录时启动图标”即可为您的账户移除）。从 Git 检出时：

```bash
cd ~/git/vosk-cli-dictation/vosk-cli-dictation/tray
python3 -m venv venv && venv/bin/pip install -e .
venv/bin/vosk-cli-dictation-tray
```

选项：`--socket PATH`（控制另一个听写的套接字）、`--dictation-command COMMAND`（图标启动听写的方式）、`--version`。见 `man vosk-cli-dictation-tray`（`docs/zh/vosk-cli-dictation-tray.1.md`）。

### 自定义

所有设置都可以在 `config/config.yaml` 中修改：快捷键、界面颜色、语音口令、各语言排版和识别别名。针对特定语料的别名示例在 `config/config.example.yaml`。完整说明见 [`docs/zh/configuration.md`](configuration.md)。

## 参与贡献

本项目开源，非常欢迎贡献！请查看**[贡献指南](../../CONTRIBUTING.md)**，也欢迎在[问题页面](https://github.com/RonanDavalan/vosk-cli-dictation/issues)提交 issue。

本项目通过人类与语言模型的非对称协作构建——参与的角色见 [CONTRIBUTORS.md](../../CONTRIBUTORS.md)。

## 致谢

本项目通过人类与语言模型的协作构建，各角色按实际分工记录。完整名单见 [CONTRIBUTORS.md](../../CONTRIBUTORS.md)。

*   **Ronan Davalan** — 架构师与仲裁者：构想、安全要求、验证与测试。
*   **Claude Code (Anthropic)** — 系统工程师与主要开发者：源代码、Debian 打包和工具链的主要作者。
*   **Gemini (Google)** — 综合分析与战略顾问。
*   **Grok (xAI)** — 外部验证者。
*   **GLM-5.3** — 交互核心审计者（盲审交叉检查）。
*   **DeepSeek V4 Flash (via OpenCode)** — 文档与网站审阅者、测试者。

## 许可证

本项目采用 **MIT 许可证**。详见 [LICENSE](../../LICENSE) 文件。
