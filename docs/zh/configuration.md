# 项目配置指南

本文提供了关于 `config/config.yaml` 文件中所有可用选项的详细说明。正确配置此文件是使应用程序能够满足您的特定需求、语言和硬件的关键。

## 语言是如何确定的？

应用程序会根据以下优先级顺序选择使用的语言：

1.  **命令行参数 (最高优先级):** 使用 `-l` 或 `--lang` 标志 (例如，`python src/main.py -l en`) 会始终覆盖所有其他设置。

2.  **已选择的配置：** 在运行会话中选择的语言或模型 (`set-lang`, `set-model`)，存储在 `~/.local/state/vosk-cli-dictation/selection.yaml`。 `config.yaml` 永远不会被程序修改。

3.  **`default_model` 设置：** 一个来自 `config.yaml` 的语言代码。当使用 `system` (默认值，也用于当该键不存在时) 时，如果已安装该语言的模型，应用程序将遵循会话的语言 (依次为 `LC_ALL`, `LC_MESSAGES`, 然后是 `LANG` )；否则，使用英语。

`vosk-cli-dictation --diagnose` 打印出语言和模型的信息，以及每个信息的来源（`cli`, `selection`, `config` 或 `system`）。

## `config.yaml` 的一般结构

配置文件被组织成逻辑部分：

```yaml
# Example of the main sections
vosk_models: [...]
default_model: "..."
control_socket: true
audio: [...]
recognition: [...]
sleep: [...]
clipboard: [...]
injection: [...]
language_settings: [...]
refine: [...]
hotkeys: [...]
sound_file: "..."
theme: [...]
```

## 本地覆盖设置（`config_local.yaml`）

为了将特定于机器的配置调整排除在版本控制之外，请创建一个
`config_local.yaml` 文件，该文件位于实际使用的配置文件旁边（其路径在启动时会打印出来，也可以通过 `vosk-cli-dictation --diagnose` 查看）。它定义的所有键都会深度合并到主配置文件中：嵌套的配置项逐个键进行合并，因此您只需要重复需要更改的叶子节点。该文件列在 `.gitignore` 中，并且永远不会自动创建。

```yaml
# config_local.yaml — merged over config.yaml, this machine only
language_settings:
  fr:
    voice_commands:
      wake_phrase: "démarre"
      stop_phrase: "zut"
```

一个词的唤醒或停止指令虽然方便，但比双词的工厂默认设置风险更高：一个常用词更容易在句子中间被触发，而一个短词经常会被识别为低于 `recognition.confidence_threshold` 的内容，
在这种情况下，停止指令会被忽略而不是执行。如果需要，可以在同一文件中降低该语言的阈值。

将 `VOSK_IGNORE_LOCAL_CONFIG=1` 设置为仅加载 `config.yaml` 并跳过一次运行的覆盖层（测试套件会这样做，以便它始终看到已发布的默认值）。

## 详细配置说明

### `vosk_models`

一个定义了可用的Vosk语音识别模型的列表。

-   **`name`** (字符串): 模型的一个唯一、简短名称 (例如，`fr`, `en`)。
-   **`path_relative`** (字符串): 解压后的 Vosk 模型文件夹的相对路径。解析顺序如下：首先是 `$XDG_DATA_HOME/vosk-models/` (默认值为 `~/.local/share/vosk-models/`)，然后是 `/usr/share/vosk-models/`，最后是项目根目录（如果从 Git 仓库运行）。如果存在，则首先找到的目录优先。也可以指定绝对路径，绝对路径始终具有最高优先级。请参阅手册页的 "CONFIGURATION" 部分，以获取完整的解析顺序。

```yaml
vosk_models:
  - name: "en"
    path_relative: "vosk-model/vosk-model-small-en-us-0.15"
  - name: "fr"
    path_relative: "vosk-model/vosk-model-small-fr-0.22"
  - name: "de"
    path_relative: "vosk-model/vosk-model-small-de-0.15"
  - name: "es"
    path_relative: "vosk-model/vosk-model-small-es-0.42"
  - name: "zh"
    path_relative: "vosk-model/vosk-model-small-cn-0.22"
```

启动时，如果声明了模型但未在磁盘上找到，则会报告该错误并跳过；只有在无法加载任何模型时，启动才会失败。

### `default_model`

启动时加载的语音模型语言：与 `vosk_models` 列表中某个 `name` 一致的语言代码，或 `system`（出厂值，缺少该键时也使用它），即当会话语言（依次为 `LC_ALL`、`LC_MESSAGES`、`LANG`）已安装对应模型时跟随该语言，否则使用英语。用 `-l` 指定的语言，或从运行中的会话记住的语言，优先。

```yaml
default_model: system
```

### `control_socket`

布尔值，默认为 `true`。启用时，运行会话会监听位于 `$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` 的 Unix 套接字 (模式为 `0600`)，以便控制子命令 (如 `--toggle`, `--sleep-toggle`, `--status`, `--stop`, ...) 可以控制它。将其设置为 `false` 可完全禁用套接字；此时，该工具仍然可以交互式使用，但无法通过绑定的快捷方式进行控制。

```yaml
control_socket: true
```

### `audio`

麦克风的参数。

-   **`sample_rate`** (整数): 您的模型训练时使用的采样率（通常为 `16000`）。
-   **`channels`** (整数): 音频通道数（单声道时应为 `1`）。
-   **`frames_per_buffer`** (整数): `2048` 或 `4096` 是常见的取值。
-   **`buffer_size`** (整数): 音频缓冲区的大小。
-   **`queue_max_chunks`** (整数): 音频队列的最大深度，以 `buffer_size` 为单位（`16` ≈ 2 秒）。 当识别速度跟不上时，会丢弃最旧的块，而不是让延迟漂移；一个溢出计数器会显示在 `--status` 和 `--diagnose` 中。

```yaml
audio:
  sample_rate: 16000
  channels: 1
  frames_per_buffer: 4096
  buffer_size: 2048
  queue_max_chunks: 16
```

### `recognition`

Vosk 语音识别引擎的参数。

-   **`confidence_threshold`** (浮点数, 0.0-1.0, 默认值 `0.55`): 语音触发短语（唤醒或停止）只有在它的平均置信度达到此值时才会被执行。低于此值，唤醒短语会被视为普通文本；**停止**短语会被忽略——既不执行任何操作，也不被输入到文档中，并且会打印一个提示。可以通过在 `language_settings.<lang>` 下使用相同名称的键来针对特定语言进行覆盖。
-   **`restricted_grammar_in_listening`** (布尔值, 默认值 `true`): 在监听唤醒短语时，使用一个受限的 Kaldi 语法，该语法仅限于该短语。对于大多数模型，这可以显著降低 CPU 的空闲状态功耗，但代价是需要在唤醒时重新构建完整的识别器。将其设置为 `false` 可以保持完整的识别器在监听状态下运行。可以通过在 `language_settings.<lang>` 下使用相同名称的键来针对特定语言进行覆盖——默认配置禁用此功能，对于 `es` 来说，小型模型解码受限语法比完整语法更慢。
-   **`restricted_stop_in_dictation`** (布尔值, 默认值 `false`, 实验性): 在进行听写时，除了完整的识别器之外，还会运行一个轻量级的、仅限于停止短语的第二个识别器。它提供了一个与 `confidence_threshold` 独立的、高置信度的停止信号——这与在监听时使用的唤醒短语的机制相同。可以通过在 `language_settings.<lang>` 下针对特定语言进行覆盖；如果硬件上每个音频块进行额外的受限解码的成本过高，则将其设置为 `false`（它大约是完整解码的 5 倍）。
-   **`endpoint_hold_ms`** (整数, 默认值 `750`): 在进行听写时，Vosk 宣布的语音结束需要持续多长时间，其文本才会被输入。如果没有此延迟，完整的模型可能会丢失在短暂停顿后说出的单词，通常是最后的“句号”。较大的值可以保留更多的后续单词，并延迟输入；`0` 在第一次宣布时立即输入。单独说的标点符号会被立即输入。可以通过在特定语言下进行覆盖。通过快捷方式、图标或子命令停止时，会输入已经说出的内容，而无需等待。

```yaml
recognition:
  confidence_threshold: 0.55
  restricted_grammar_in_listening: true
  restricted_stop_in_dictation: false
  endpoint_hold_ms: 750
```

### `sleep`

-   **`releases_device`** (布尔值，默认 `true`）：在深度休眠下，关闭音频流，以便完全释放麦克风（其LED会熄灭），并且允许其他程序使用它；唤醒时重新打开大约需要200毫秒。设置为 `false` 仅停止流，但不关闭它——设备仍然被占用，但唤醒速度会略快。

```yaml
sleep:
  releases_device: true
```

### `clipboard`

文本是通过将内容复制到剪贴板，然后模拟粘贴操作来注入的。

-   **`restore`**（布尔值，默认 `true`）：粘贴后把用户原来的剪贴板内容放回去。非文本的剪贴板内容（例如图片）既不保存也不覆盖。也可以用 `--no-clipboard-restore` 只关闭这一次运行。
-   **`restore_delay_ms`**（整数，默认 `400`）：恢复剪贴板之前，留给目标应用读取剪贴板内容的最长时间，分小段轮询。如果剪贴板已被别的程序改写，等待提前结束。
-   **`defer_restore`**（布尔值，默认 `false`）：为 `true` 时，听写的各段之间不恢复剪贴板，只在会话结束时（暂停、`--finalize`、休眠、退出）恢复一次原内容。可避免 Wayland 加 GTK 应用下粘贴出旧内容的竞争问题，代价是听写期间剪贴板不恢复。
-   **`confirm_timeout_ms`**（整数，默认 `500`）：发送粘贴按键之前，等待确认剪贴板确实包含我们文字的最长时间。

```yaml
clipboard:
  restore: true
  restore_delay_ms: 400
  defer_restore: false
  confirm_timeout_ms: 500
```

### `injection`

-   **`paste_combo`** (字符串，默认值：`ctrl+v`) 和 **`terminal_paste_combo`** (默认值：`ctrl+shift+v`）：用于粘贴的快捷键组合。在 X11 环境下，会检查当前窗口的窗口类，并与 `terminal_window_classes` 进行比较，以自动选择合适的快捷键；在 Wayland 环境下，由于没有焦点窗口 API，因此会使用 `paste_combo`，除非您对其进行覆盖。
-   **`terminal_window_classes`** (列表)：在 X11 环境下，被视为终端的窗口类。
-   **`ydotool_keycodes`** (映射)：物理 Linux 键码，仅在 `ydotool` 的备用方案中使用。如果该备用方案实际被使用，请在非 QWERTY 布局下覆盖这些键码；标准的 Wayland 方案 (`wtype`) 使用键符号，并且与布局无关。

```yaml
injection:
  paste_combo: "ctrl+v"
  terminal_paste_combo: "ctrl+shift+v"
  terminal_window_classes: ["konsole", "gnome-terminal-server", "xterm", "st", "alacritty", "kitty", "foot"]
  ydotool_keycodes: {}
```

### `language_settings`

本部分包含特定于某种语言的设置。出厂配置包含五个：`en`, `fr`, `de`, `es`, `zh`。较早版本编写的配置文件会从出厂文件中获取其缺少的部分；文件本身永远不会被重写。

-   **`voice_commands`**: 该语言的两个特殊词语 `wake_phrase` 和 `stop_phrase`。这两个词语使得普通句子通常不会触发它们。比较短语时，重音不计：例如，`demarre` 匹配 "démarre"。 (为了向后兼容，以前的单字 `start_word` / `stop_word` 键仍然有效。)
-   **`punctuation`**: 一个用于自动插入标点的字典，按逻辑分组。西班牙语的 `¿` 和 `¡` 仅通过显式命令 (`"abrir interrogación"`, `"abrir exclamación"`) 插入，绝不自动插入。两个可选的键，在 `language_settings.<lang>.punctuation` 下针对每种语言进行设置，控制识别模式：**`mode`** (默认为 `"inline"`, 或 `"explicit"`) 和 **`trigger`** (在 `explicit` 模式下，用于控制标点符号的触发词，例如法语的 `"ponctuation"`, 英语的 `"punctuation"`）。在 `explicit` 模式下，标点符号命令仅在紧接其前的 `trigger` 存在时才被转换——触发词会被消耗，并且不会被输入；否则，单词会被逐字输入 (例如 `"ponctuation virgule"` → `,`, 但单独的 `"virgule"` 仍然是一个单词)。触发词仅在后面跟随已知命令时才会被消耗，因此它也可以在其他地方被当作普通单词进行输入。当您需要输入包含标点符号名称的文本时，请使用 `explicit`；对于快速正式的输入，请保留 `inline`。
-   **`typography`**: 每种语言的输出规则 — 参见下文。
-   **`recognition_aliases`**: 用于纠正来自 Vosk 的常见识别错误。提供的表格仅包含通用的、无争议的修正 (例如 `"de points": "deux points"` )；法语表格也包含连字符的同音词 `"tirer"`, `"tirés"`, `"tirait"`, `"tirez"` (所有映射到 `"tiret"` )，因为较小的法语模型会将连字符命令识别为这些词。特定语料库的修正位于 `config/config.example.yaml` 中，可以复制和修改。
-   **`isolated_aliases`**: 类似于 `recognition_aliases`, 但仅在整个语句是该单词时才应用。法语表格包含 `"poids": "point"` 和 `"gueule": "virgule"`：完整的法语模型会将单独的 "point" 识别为 "poids"，将单独的 "virgule" 识别为 "gueule"，而 "le poids" 在句子中则保持不变。将 `isolated_aliases: {}` 设置为关闭此功能。如果配置文件中缺少某个语言的 `isolated_aliases` 键，则使用提供的表格。单独的 "d'interrogation" 会被读作 "point d'interrogation" (`?` )：在停顿后，模型可能会丢弃其第一个单词。
-   **`custom_vocabulary`**: 一个用于区分大小写的修正字典，在应用别名之后使用 (例如 `"ia": "IA"` )。

#### `recognition.*` 的各语言特定设置。

这些键中的任何一个，通常在全局 `recognition` 块中设置一次，都可以针对单个语言被覆盖，方法是在 `language_settings.<lang>`（每个语言的值）下重复定义它——每个语言的值优先。 默认配置使用此方法来设置 `es` (`restricted_grammar_in_listening: false`)。

| 键 | 针对某语言覆盖后的效果 |
|---|---|
| `confidence_threshold` | 该语言的触发短语置信度阈值 |
| `restricted_grammar_in_listening` | 监听时，使用受限的语法解码 |
| `restricted_stop_in_dictation` | 实验性的，在听写时使用的第二个识别器 |
| `wake_discard_ms` | 唤醒后，立即丢弃音频，以消除意外的语音 |
| `endpoint_hold_ms` | 在完成听写后，显示文本之前的延迟时间 |

```yaml
language_settings:
  es:
    restricted_grammar_in_listening: false   # per-language override
    confidence_threshold: 0.5                 # per-language override
    voice_commands: [...]
```

```yaml
language_settings:
  fr: # Settings for French
    voice_commands:
      wake_phrase: "active dictée"
      stop_phrase: "stop dictée"
    punctuation:
      mode: inline
      trigger: ponctuation
      simple:
        "virgule": ","
      double:
        "point d'exclamation": "!"
      layout:
        "nouvelle ligne": "\n"
      special:
        "ouvrez la parenthèse": "("
    typography:
      thin_space: true
      space_before: ["?", "!", ":", ";", "»"]
      space_after: [",", ".", ";", ":", "?", "!"]
      capitalize_sentence_start: true
      quote_open: "« "
      quote_close: "»"
    recognition_aliases:
      "de points": "deux points"
    custom_vocabulary:
      "ia": "IA"
```

#### `typography`

替换了之前硬编码的法语分支。 针对每种语言：

-   **`thin_space`**（布尔值）：在 `space_before` 列出的符号前插入窄不换行空格（U+202F）。法语为 `true`，其他语言为 `false`。如果窄空格影响 `grep` 或终端，请关闭。
-   **`space_before`**（列表）：需要前置分隔符的符号（`thin_space` 时用窄空格，否则用普通空格）。英语、德语、西班牙语和中文为空。
-   **`space_after`**（列表）：后面要加空格的符号。
-   **`capitalize_sentence_start`**（布尔值）：把每句话的第一个词首字母大写。德语只在句首大写——普通名词保持识别结果，因为可靠的名词大写需要形态分析器。
-   **`quote_open`** / **`quote_close`**：开引号和闭引号（法语 `« »`，德语 `„ "`，中文 `“ ”`）。
-   **`word_spacing`**（布尔值，默认 `true`）：中文为 `false`。模型在词之间放的空格会在输入时删除（两个拉丁词之间的空格保留），标点口令按字逐一比较，无论模型怎样切分。

#### 中文

对于 `language_settings.zh`，唤醒和停止短语在模型词汇表中的单词之间保持空格（`开始 输入`, `停止 输入`）：在听取时使用的受限语法需要这样做，并且短语会被识别，无论模型如何分割它听到的内容。对于中文，`isolated_aliases` 是空的：单独说出的标点符号可能会被听成同音词（例如，`问好` 代表 `问号`，`都好` 代表 `逗号`），而这些词是普通的中文；如果您的语音需要，请在此处添加修正。

### `interaction`

听写会议的开始和结束方式。三种模式，每次只能激活一种：

```yaml
interaction:
  mode: toggle
  silence_timeout_ms: 700
```

-   **`mode`** ( `toggle` | `maintenue` | `silence`, 默认值为 `toggle` ): 默认行为与之前的版本相同：一个手势开始，另一个手势停止（唤醒/停止语音指令，`--dictation-on` / `--dictation-off` / `--finalize`）。
    -   **`maintenue`** (按住键说话): 录音时长与配置在 `hotkeys.push_to_talk` 下面的按键按住的时间完全相同。 参见下方的 `hotkeys`。
    -   **`silence`**: 单击（或唤醒短语）开始会话；如果 `silence_timeout_ms` 经过且没有解码器输出，则会话停止并复制自身，前提是至少已捕获一个单词。 在说话前的停顿不会结束空会话。
-   **`silence_timeout_ms`** (整数，默认值为 `700` ):  对于 `silence` 模式，静音延迟时间。 可以在 `language_settings.<lang>.silence_timeout_ms` 中针对每种语言进行覆盖，模式与 `recognition.confidence_threshold` 相同。

在所有模式下，语音停止指令和 `--finalize` / `--cancel` 仍然作为安全保障起作用—— 没有任何模式会移除现有的停止方式。

### `refine`

在每次完成的语句被输入之前，使用 `faster-whisper` 进行优化（请参阅 README 文件，"使用 Whisper 对每个语句进行优化"）。 当 `engine` 为 `none` 时，没有任何内容会改变。

```yaml
refine:
  engine: none
  model: auto
  device: auto
  compute_type: auto
  timeout_ms: 2000
```

-   **`engine`**（`none` | `whisper`，默认 `none`）：`whisper` 开启精修。`faster-whisper` 必须安装在听写所用的 Python 环境中（可选包 `vosk-cli-dictation-whisper` 会安装它，Git 检出时用 `pip install faster-whisper`）；`vosk-cli-dictation --diagnose` 会说明是否已安装。
-   **`model`**（`auto` | `tiny` | `base` | `small` | `medium` | `large-v3-turbo`，默认 `auto`）：Whisper 的规格。`auto`：有可用 GPU 时用 `large-v3-turbo`，只有处理器时不做精修（处理器上没有哪种规格能在每句 500 毫秒内完成）。权重首次使用时下载到 `~/.local/share/vosk-cli-dictation/whisper-models`。
-   **`device`**（`auto` | `cpu` | `cuda`，默认 `auto`）：`auto` 在 CTranslate2 能看到显卡且 `libcublas.so.12` 可加载时使用显卡（Debian 和 Ubuntu：`sudo apt install libcublas12 libcublaslt12`），否则用处理器。没有该库时指定 `cuda` 会被拒绝并给出这个解决办法。
-   **`compute_type`**（默认 `auto`）：`cuda` 上用 `float16`，`cpu` 上用 `int8`；`int8_float16` 可节省显存。
-   **`timeout_ms`**（整数，默认 `2000`）：一句话结束后超过这个时间，就原样输入 Vosk 的文字；`--status`、`--diagnose` 和 `--info` 统计这类回退。

从图标菜单或通过 `set-refine` 选择的尺寸会被保存在 `selection.yaml` 中，并覆盖此部分设置；“恢复配置”可以清除此设置。

### `hotkeys`

通过 `pynput` 提供全局键盘快捷键。 `pynput` 监视 X 服务器，因此只要有可用的 X 服务器，它就会启动；在 Wayland 下，它只能看到通过 XWayland 运行的窗口的键盘事件（许多 Electron 和旧应用程序），而无法看到任何聚焦的本地 Wayland 窗口的键盘事件。 监听器也不会消耗键盘事件：组合键也会传递给聚焦的窗口，因此，当光标在终端中时，按下该组合键会插入一个转义序列（`^[s` 用于 `Alt+S`）。 为了实现可在所有地方生效的控制，请将控制子命令（`--toggle`, `--finalize`, `--sleep-toggle`）绑定到您桌面系统的快捷键设置中，而不是使用此方法。

-   **`pynput_enabled`** (布尔值，默认 `true`）：在所有会话类型中生效。设置为 `false` 则永远不会启动 `pynput` 监听器。
-   **`push_to_talk`** (单个键名，默认 `ctrl_r`）：在 `interaction.mode: maintenue` (推送到说) 中按住的键。 只能是一个键，不能是组合键——释放组合键中的一个键可能会产生歧义。 与下面的快捷方式一样，在 X11/XWayland 环境下，它会尽力实现。 在原生 Wayland 环境下，请绑定一个能够区分按键按下和释放的快捷方式工具（`sway bindsym --release`, `xbindkeys`）到 `vosk-cli-dictation --dictation-on` / `--finalize`。
-   **`pynput_keys`**: 快捷方式的 Pynput 键列表。
-   **`display_name`**: 在帮助信息中显示的字符串。

```yaml
hotkeys:
  pynput_enabled: true
  push_to_talk: "ctrl_r"
  toggle_recording:
    pynput_keys: ["alt_l", "h"]
    display_name: "[Alt+H]"
  finalize_session:
    pynput_keys: ["alt_l", "s"]
    display_name: "[Alt+S]"
  sleep_toggle:
    pynput_keys: ["alt_l", "w"]
    display_name: "[Alt+W]"
```

-   **`toggle_recording`** (默认值: `Alt+H`): 启动或暂停当前的听写。
    在暂停状态下，麦克风仍然保持活动，并且语音唤醒功能仍然有效。
-   **`finalize_session`** (默认值: `Alt+S`): 停止听写，并将积累的文本复制到剪贴板。
    该快捷键可能会影响当前窗口（如上所述），并且可能无法识别原生 Wayland 窗口。
    建议使用 **`vosk-cli-dictation --finalize`** 并将其绑定到桌面快捷键。
-   **`sleep_toggle`** (默认值: `Alt+W`): 切换到**深度休眠**，这是一种与上述两种状态不同的第三种状态。
    在深度休眠下，音频流会被关闭（麦克风被释放），并且语音识别被阻止，因此 CPU 使用率会降至接近零。
    但是，只有在再次关闭深度休眠后，才能听到唤醒短语。
    只有 **`Alt+W`** 快捷键本身在深度休眠下仍然有效，因为它不依赖于音频。
    如果在听写正在进行时触发深度休眠，它会首先干净地停止听写（就像按下了 **`Alt+H`** 快捷键一样），
    因此不会丢失任何语音。

    ```bash
    # How to test / how to run
    cd ~/git/vosk-cli-dictation/vosk-cli-dictation
    source vosk-env/bin/activate
    python3 src/main.py
    # Alt+W toggles sleep mode; Alt+H toggles dictation; Alt+S finalizes and copies.
    ```

#### 在 KDE Plasma (Wayland) 上设置快捷键。

在 Plasma Wayland 会话中，`pynput` 只能接收到来自 XWayland 窗口的键盘事件，因此上述 `hotkeys` 部分对于原生 Wayland 窗口来说不可靠。请将控制子命令绑定到 Plasma 自己的快捷键，这是在所有地方都有效的方法：

1.  打开 **系统设置 → 键盘 → 快捷键 → 添加新建 → 命令或脚本**。
2.  为每个操作添加一个条目：
    -   `vosk-cli-dictation --toggle` — 启动或暂停听写
    -   `vosk-cli-dictation --finalize` — 停止并复制已积累的文本
    -   `vosk-cli-dictation --sleep-toggle` — 进入或退出深度休眠
3.  为每个条目分配一个键 — 例如 `Meta+D`, `Meta+F`, `Meta+W`。 避免使用 `Alt` 组合，因为这些组合通常被应用程序使用。
4.  应用。 快捷键会执行命令，该命令通过其控制套接字连接到正在运行的会话；没有按键事件到达当前窗口，因此不会将任何内容泄漏到终端。

如果 `vosk-cli-dictation` 不在 `PATH` 中（例如，不是一个原生包，而是一个 Git 仓库的检出），则将快捷方式指向该检出目录，并根据你的克隆路径进行调整：

```
~/git/vosk-cli-dictation/vosk-cli-dictation/vosk-env/bin/python3 \
  ~/git/vosk-cli-dictation/vosk-cli-dictation/src/main.py --toggle
```

### `sound_file`

通知声音文件的绝对路径（例如：`.oga`, `.wav`）。

```yaml
sound_file: "/usr/share/sounds/freedesktop/stereo/audio-volume-change.oga"
```

### `theme`

本部分允许您自定义控制台中应用程序的颜色。这些值必须是有效的 `colorama` 颜色名称（例如：`GREEN`, `RED`, `BLUE`）。

-   **`ready_message`**: "脚本已准备就绪" 消息的颜色。
-   **`help_text`**: 帮助消息块的主要颜色。
-   **`help_title`**: 帮助消息中标题的颜色。
-   **`info`**, **`success`**, **`warning`**, **`error`**: 状态消息的颜色。

```yaml
theme:
  ready_message: "GREEN"
  help_text: "BLUE"
  help_title: "CYAN"
  info: "BLUE"
  success: "GREEN"
  warning: "YELLOW"
  error: "RED"
```
