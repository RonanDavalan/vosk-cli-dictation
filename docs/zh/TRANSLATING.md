# 如何进行项目翻译

感谢您对让这个项目惠及更多人的兴趣！翻译界面是贡献价值最高的方式之一。

本指南将引导您完成添加新语言或改进现有语言的流程。

## 翻译工作流程概述

该项目使用标准的 `gettext` 系统进行国际化。流程如下：
1.  **提取 (Extract):** 从 Python 代码中提取英文源字符串，并将其保存到模板文件中 (`messages.pot`)。
2.  **更新 (Update):** 使用该模板文件来更新各个语言文件 (`messages.po`)。
3.  **翻译 (Translate):** 您需要编辑您所选语言的 `.po` 文件，以提供翻译内容。
4.  **编译 (Compile):** 将可读的 `.po` 文件编译成机器可读的 `.mo` 文件，应用程序将使用该文件。

一个辅助脚本，`manage_translations.sh`，可以自动完成这些步骤中的大部分。

## 添加或改进翻译

### 前置条件

-   项目的本地克隆仓库。
-   项目的虚拟环境配置 (参见 `README.md`)。
-   一个支持 UTF-8 编码的文本编辑器 (例如 VS Code, Kate, Gedit 等)。

### 第一步：准备您的语言文件

首先，找到你所使用的语言的两个字母代码（例如，`es` 代表西班牙语，`de` 代表德语，`it` 代表意大利语）。

**如果您正在改进现有语言 (例如，法语 `fr`):**
您只需要确保您的本地文件是最新的。运行更新命令：

```bash
./manage_translations.sh update 
```

这会将源文件中所有新的英文字符串添加到您语言的`.po`文件中。

**如果您正在添加一种新的语言：**
1.  激活虚拟环境：`source vosk-env/bin/activate`
2.  使用 `pybabel init` 命令创建一个新的 `.po` 文件，用于您的语言。将 `[lang]` 替换为您的语言代码（例如：`es`）：

    ```bash
    pybabel init -i locales/messages.pot -d locales -l [lang]
    ```

这会创建一个新的文件夹和文件，例如：`locales/es/LC_MESSAGES/messages.po`。

### 第二步：翻译消息

1.  打开您语言的 `.po` 文件，该文件位于 `locales/[lang]/LC_MESSAGES/messages.po`。
2.  您会看到类似这样的文本块：

    ```po
    #: src/main.py:34
    msgid "Checking external dependencies..."
    msgstr ""
    ```

3.  您的任务是将 `msgstr` 行填写为 `msgid` 行上方文本的正确翻译。

    ```po
    #: src/main.py:34
    msgid "Checking external dependencies..."
    msgstr "正在检查外部依赖……"
    ```

4.  **重要提示：**
    *   如果看到类似 `{model_name}` 的占位符，请务必在翻译中也包含它们。例如：

        ```po
        msgid "Model '{model_name}' is already loaded."
        msgstr "模型 '{model_name}' 已经加载。"
        ```

*   保留特殊字符，例如 `\n` (换行符)。
*   使用 UTF-8 编码保存文件。

### 第三步：编译并测试您的翻译。

一旦你完成翻译，你需要将你的 `.po` 文件编译成 `.mo` 文件。

从项目根目录运行编译命令：

    ```bash
    ./manage_translations.sh compile
    ```

2. 现在，您可以运行应用程序并强制使用您选择的语言，以测试您的更改。

    ```bash
    python src/main.py --lang [lang]
    ```

你应该能在控制台中看到你的翻译信息。

### 第四步：提交您的贡献

一旦您对您的翻译感到满意，请通过 GitHub 的 Pull Request 提交，以便大家可以受益于您的工作！

提交您对 `.po` 文件的修改：

    ```bash
    git add locales/[lang]/LC_MESSAGES/messages.po
    git commit -m "i18n: add/update [Language Name] translation"
    ```

    (e.g., `i18n: add Spanish translation`)
2.  推送你的分支并发起 Pull Request。

再次感谢您的贡献！
