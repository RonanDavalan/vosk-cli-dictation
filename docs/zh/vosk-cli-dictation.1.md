% VOSK-CLI-DICTATION(1) vosk-cli-dictation | 用户命令
% Ronan Davalan
% 2026-11-27

# 名称

vosk-cli-dictation：命令行的离线、全系统语音听写工具。

# 概要

**vosk-cli-dictation** [**-l** *LANG* | **--lang** *LANG*]

**vosk-cli-dictation** **\--diagnose**

**vosk-cli-dictation** **\--version**

**vosk-cli-dictation** **\--download-model** [*LANG*] [**\--model-size** *small*|*big*]

**vosk-cli-dictation** {**\--status** | **\--toggle** | **\--dictation-on** | **\--dictation-off** | **\--finalize** | **\--cancel** | **\--sleep** | **\--wake** | **\--sleep-toggle** | **\--stop** | **\--info**}

# 描述

**vosk-cli-dictation** 是一款 Linux 平台的命令行听写工具，它基于离线的 Vosk 语音识别引擎。该工具会持续监听麦克风，并将识别出的文本直接输入到当前拥有键盘焦点的应用程序中（例如终端、浏览器、编辑器或其他窗口），因此它可以在整个系统中运行，而不仅仅是在单个程序内部。

所有语音识别都在本地运行：音频或转录的文本绝不会发送到远程服务器。

听写功能可以通过语音指令启动和停止（每个语言都可配置一个唤醒词和一个停止词），也可以通过控制指令绑定到桌面键盘快捷键。此外，当不需要使用时，可以将其置于休眠状态，以完全释放麦克风并暂停语音识别，而无需退出程序。

每个用户在同一时间只能运行一个会话。它会在 `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` (模式 `0600`) 打开一个私有的 Unix 套接字。使用相同的命令，但带有控制标志（参见“控制正在运行的会话”），它会连接到该套接字，而不是启动一个新的会话。

为了将文本注入，需要两种工具：一个按键模拟器和一个剪贴板工具。
在 Wayland 下，需要 **wtype** 加上 **wl-clipboard**；如果缺少 **wtype**，按键模拟会回退到 **ydotool**（它需要 `ydotoold` 守护进程以及对 `/dev/uinput` 的访问），但仍然需要 **wl-clipboard**。在 X11 下，需要 **xdotool** 加上 **xclip**。原生软件包依赖于 **wl-clipboard**（Debian 软件包也推荐 **xclip**）；从 Git 检出时，必须自行安装它们。如果没有剪贴板工具，输入的文本永远无法到达剪贴板，粘贴操作会重新插入上次手动复制的内容。将您的用户添加到 `input` 组是仅用于 **ydotool** 的回退机制；**wtype** 和 **xdotool** 不需要。**vosk-cli-dictation \--diagnose** 会报告哪些工具、音频设备和剪贴板访问可用，然后退出。

通过 `pynput` 监听 X 服务器实现的全局热键：在 Wayland 下，它们只能作用于通过 XWayland 运行的窗口，而无法作用于任何聚焦的本地 Wayland 窗口。 将控制子命令绑定到您桌面系统的快捷键设置，以实现可在所有地方生效的控制功能。

# 选项

**-l** *LANG*, **--lang** *LANG*
:   强制指定本会话的界面和语音识别语言 (例如: `en`, `fr`, `de`, `es` 或 `zh`), 覆盖已记住的选择以及配置文件中的 `default_model` 值。 *LANG* 必须与配置文件中 `vosk_models` 下声明的模型名称相匹配。

**\--version**
:   打印版本信息并退出。

**\--diagnose**
:   检查环境（会话类型、注入后端、工具、模型、
    音频输入、剪贴板、控制socket），然后退出。如果所有检查都通过，退出状态码为 `0`。

**\--download-model** [*LANG*]
:   将 *LANG* 语言的 Vosk 模型（或在省略 *LANG* 时为当前语言）下载到 `~/.local/share/vosk-models/`，并验证其校验和，然后退出。 如果没有安装任何模型，首次运行时会提供一个交互式选项来下载模型。

**\--model-size** *small*|*big*
:   关于 **\--download-model**：指小型模型（默认）或完整模型。
    完整模型的大小取决于语言，约为 1.3 到 1.9 GB，解压时需要大约三倍的可用磁盘空间。

# 控制运行会话

以下每个标志连接到正在运行的会话的套接字，执行操作，打印会话在接收到命令时报告的状态（`OK DICTÉE`, `OK ÉCOUTE`, `OK VEILLE`；操作立即生效，然后 **\--status** 会给出新的状态）或 `ERR <reason>`，并退出。 它们旨在被绑定到桌面键盘快捷键。

**\--status**
:   打印当前状态，但不进行任何修改。当选择一个优化引擎时，第二行会显示其计数器。

**\--info**
:   在一行中打印当前会话的完整状态：`OK`，后跟一个
    JSON 对象（`state`, `lang`, `lang_source`, `langs`, `model`, `models`,
    `loading`, `last_error`…）。

**\--toggle**
:   在听写（DICTÉE）和监听（ÉCOUTE） 之间切换。

**\--dictation-on**, **\--dictation-off**
:   强制开启或关闭听写。

**\--finalize**
:   停止听写并将已积累的文本复制出来——相当于停止指令。

**\--cancel**
:   丢弃当前会话缓冲区，无需输入任何内容。

**\--sleep**, **\--wake**, **\--sleep-toggle**
:   进入、退出或切换深度休眠 (VEILLE)。

**\--stop**
:   干净地关闭正在运行的会话。

另有四个请求直接写入套接字（例如
`printf 'set-lang en\n' | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`）。它们可以在不重启的情况下修改一个正在运行的会话：

`set-lang` *fr*|*en*|*de*|*es*|*zh*|*system*
:   更改语言。该语言的模型，在安装时的当前大小，会在后台加载，并在两句话之间替换当前模型。

`set-model` *文件夹*
:   切换到安装的模型文件夹，该文件夹在 **\--info** 的 `models` 字段中列出。

`set-refine` *none*|*whisper:SIZE*
:   设置 Whisper 对每句话的精修 (SIZE: *tiny*, *base*, *small*, *medium*, *large-v3-turbo*)。 模型在后台加载，同时Vosk正在输入文本；首次使用时会下载其权重。 如果未安装 `faster-whisper`，则显示 `ERR unsupported`。

`reset-selection`
:   忘记记住的选择（包括精修），回到 `config.yaml` 或系统语言给出的设置。不带参数。

这四个请求立即回复 `OK <state>`，或 `ERR bad-argument`、`ERR no-model`、
`ERR busy`。加载失败时保留当前模型，原因见 **\--info** 的 `last_error`。选择记录在 `selection.yaml` 中。

# 语音指令

唤醒词和停止词都由两个词组成，可按语言在
`language_settings.<lang>.voice_commands` 中配置。用两个词而不是一个词，是为了让普通句子不会误触发。
出厂配置如下：

英语
:   说 **"start dictation"** 开始，说 **"stop dictation"** 结束并把结果复制到剪贴板。

法语
:   **"active dictée"** / **"stop dictée"**。

德语
:   **"diktat starten"** / **"diktat stoppen"**。

西班牙语
:   **"iniciar dictado"** / **"terminar dictado"**。

中文
:   **"开始 输入"** / **"停止 输入"**。中文输入时字符之间没有空格，使用全角标点
    （`逗号` ，、`句号` 。、`问号` ？）。

只有当触发词的平均识别置信度超过 `recognition.confidence_threshold` (默认值 `0.55`, 可按语言自定义) 时，才会执行相应的操作。低于阈值的停止词会被忽略——既不执行任何操作，也不输入到文档中——并且会打印一个提示；请重复该词，或者使用 `--finalize`。在听写过程中，一个轻量级的识别器专门用于识别停止词，它提供一个独立的、置信度高的停止词识别功能，与上述阈值无关 (`recognition.restricted_stop_in_dictation`, 默认关闭，可按语言自定义)。如果一个词组连续说两次，则会将其输入到文档中，而不是触发相应的操作。

在听写过程中，当语音结束时，文本会立即被输入 `recognition.endpoint_hold_ms` (默认 `750`)，以防止在短暂停顿后说出的词语丢失。通过快捷键、图标或子命令，可以输入之前已经说过的内容。

标点符号和布局词语（如逗号、句号、换行符等）也由语音控制；完整的、针对每种语言的列表定义在 `language_settings.<lang>.punctuation` 中，并在配置文件中，并且程序启动时会自行打印出来。

# 触发模式

`interaction.mode` 在配置文件中，用于选择听写会话的开始和停止方式。 默认设置 `toggle`，与之前的版本相同：一个手势开始，另一个手势停止（可以是语音指令、快捷键或控制子命令）。 还有另外两种模式：

**maintenue**
:   推按键说话。录音时长与配置在 `hotkeys.push_to_talk` 下面的键保持一致 (默认值为 `Ctrl_R`，单个键，不是组合键)。 类似于下面的快捷键，采用最佳努力的 X11/XWayland 方式；在原生 Wayland 环境下，请绑定一个能够区分按键按下 (key-down) 和按键释放 (key-up) 的快捷工具 (例如 `sway bindsym --release`, `xbindkeys`) 到 **\--dictation-on** / **\--finalize**。

**silence**
:   按一次（或说唤醒词）开始会话；识别到至少一个词之后，如果连续
    `interaction.silence_timeout_ms`（默认 `700`，可按语言覆盖）没有任何解码结果，
    会话自动停止并复制——开口前的犹豫不会结束一个空会话。

在所有模式下，语音停止短语以及 **\--finalize** / **\--cancel** 仍然作为安全保障起作用。

# 快捷键

`pynput` 全局热键会在任何时候开始，只要 X 服务器可用且
`hotkeys.pynput_enabled` 为真。 `pynput` 监视 X 服务器，因此在
Wayland 下，热键仅影响通过 XWayland 运行的窗口（许多
Electron 和旧应用程序），而不会影响任何聚焦的本机 Wayland 窗口；
绑定到桌面快捷方式的控制子命令会覆盖所有窗口。
`pynput` 监听器也不会消耗键盘事件：该组合键也会传递给聚焦的窗口，因此，当光标在终端中时，按下该组合键会插入一个转义序列（例如 `^[s` 用于 **Alt+S**）。
要从任何窗口干净地停止，请将 **\--finalize** (或 **\--toggle**, **\--sleep-toggle**) 绑定到桌面键盘快捷方式。
默认配置定义了：

**Alt+H**
:   启用或禁用听写。 此功能仅暂停或恢复；它**不会**
    将任何内容复制到剪贴板，与 **Alt+S** 和停止短语不同。
    在暂停状态下，麦克风仍然处于活动状态，并且唤醒短语仍然有效。

**Alt+S**
:   停止当前的听写，并将已积累的文本复制到剪贴板——等同于停止短语。此快捷键也会影响到当前窗口（如上所述），并且无法作用于原生 Wayland 窗口；建议使用 **--finalize** 并将其绑定到桌面快捷键。

**Alt+W**
:   切换深度休眠，这是一种与上述两种状态不同的第三种状态。在深度休眠下，音频流会被关闭（麦克风被释放），并且语音识别功能被禁用，因此 CPU 使用率降至接近零；只有在关闭深度休眠后，才能听到唤醒指令。即使在睡眠状态下，**Alt+W** 本身仍然在运行，因为它不依赖于音频。在听写过程中触发深度休眠，会先干净地停止听写，从而避免在句子中间丢失音频。

**Ctrl+C**
:   退出程序。

前三个快捷键可以在配置文件中的 `hotkeys` 部分进行配置。 **Ctrl+C** 无法配置：它是一个标准的中断信号，始终处于激活状态，并且无法通过配置进行重新映射。

`hotkeys.push_to_talk` (默认值：`ctrl_r`) 是一个第四个、单键的条目，仅在 `interaction.mode` 为 `maintenue` 时使用——请参考上面的触发模式。

# 手动命令

在程序运行期间，在程序的终端窗口中输入以下命令并按下回车键，也可以控制程序：

**/cancel**
:   停止当前的录制会话，不输出任何文本。

**/delete-word**
:   删除刚刚输入的最后一个单词。

**/nl**
:   插入新行（模拟按下回车键）。

# 配置

运行时行为由一个 YAML 配置文件控制，该配置文件包含以下内容：可用的语音模型、音频参数、语音识别置信度阈值、特定语言的语音指令和标点符号、快捷键、通知声音以及控制台颜色主题。

配置文件由以下第一个匹配的规则确定；一旦某个规则匹配成功，则不再检查剩余的规则。

1. 如果设置了 **VOSK_CONFIG** 环境变量，则使用该环境变量中指定的路径。该路径将原样使用；系统不会自动创建它。
2. `config/config.yaml`，相对于项目目录，当从 Git 仓库（开发模式）运行程序时。
3. `$XDG_CONFIG_HOME/vosk-cli-dictation/config.yaml` (默认值：`~/.config/vosk-cli-dictation/config.yaml` )。当从原生软件包安装时，系统会在首次运行时自动创建该文件，并从默认模板进行初始化。
4. 软件包中包含的默认模板文件，只读。

优先选择 **\--lang** 选项（如果已提供）；
否则，选择已记住的选项 (`selection.yaml`)；
否则，选择配置文件中的值 `default_model`，其中 `system`（默认值）表示当安装了相应模型时，使用会话的语言 (`LC_ALL`, `LC_MESSAGES`, 然后是 `LANG`)，否则使用英语。**\--diagnose** 会打印每个值及其来源。

请参阅项目文档中的**configuration.md**部分，以获取所有配置项的完整参考。

# 文件

`~/.config/vosk-cli-dictation/config.yaml`
:   每个用户的配置文件 (原生包安装)。

`/usr/share/vosk-cli-dictation/config.yaml`
:   工厂配置模板（原生包安装），只读。

`~/.local/share/vosk-models/`
:   Vosk声学模型默认搜索位置（原生包安装）。

`config/config.yaml`
:   当从 Git 仓库检出时使用的配置文件。

`vosk-model/`
:   当从 Git 仓库运行 Vosk 时，默认情况下搜索声学模型的路径。

`~/.local/state/vosk-cli-dictation/selection.yaml`
:   在运行过程中记住的语言和模型设置；下次启动时会自动加载。删除该设置会恢复到配置文件中的默认设置。

`~/.local/share/vosk-cli-dictation/whisper-models/`
:   首次使用时，会下载 Whisper 的权重文件，其大小位于配置文件的 (**refine**) 部分。

`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`
:   正在运行的会话的控制套接字（模式 `0600`）。 在正常退出时会被移除；如果由于崩溃而留下的无效套接字，将在下次启动时被检测并替换。

# 平台

vosk-cli-dictation 以原生软件包的形式提供，适用于以下系统：**Debian** 12 及更高版本和 Ubuntu 24.04 及更高版本 (`sudo apt install ./vosk-cli-dictation_*_all.deb`)，**Fedora** (`sudo dnf install ./vosk-cli-dictation-*.noarch.rpm`)，**openSUSE** Leap (`sudo zypper install ./vosk-cli-dictation-*.noarch.rpm`) 以及 **Arch** Linux (`sudo pacman -U ./vosk-cli-dictation-*.pkg.tar.zst`)。安装和诊断过程在容器中进行验证；容器无法验证麦克风或图形会话中的键盘输入。

# 退出状态

**0**
:   程序正常退出，包括在按下 **Ctrl+C** 之后。

非零值
:   启动失败：未找到 **ydotool** 或 **xdotool**，无法加载语音识别模型，或无法打开音频设备。

# 示例

使用默认语言启动听写会话：

```
vosk-cli-dictation
```

启动英语会话：

```
vosk-cli-dictation --lang en
```

# 参见

**vosk-cli-dictation-tray**(1)，即通知栏中的图标。

Vosk模型和下载：*https://alphacephei.com/vosk/models*

项目主页：*https://vosk.davalan.fr/*

# 已知问题

向项目的缺陷跟踪器报告问题：
*https://github.com/RonanDavalan/vosk-cli-dictation/issues*

# 作者

Ronan Davalan，以及在CONTRIBUTORS.md中列出的贡献者。
