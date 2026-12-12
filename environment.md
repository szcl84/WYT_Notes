# WYT_Notes 工作区环境

> 本文件由环境扫描生成于 2026-10-13（Asia/Shanghai）。
> 用途：供 AI 代理在会话中快速校准环境认知；凡涉及编译、运行、调试、路径与环境配置之事，应先读取本文件。
> 若发现与实际不符，以实地勘察为准，并顺手更新本文件。

## 1. 系统与编辑器

| 项目 | 值 |
| ---- | ---- |
| 操作系统 | Windows 10 Home China 25H2（Build 26200.9457） |
| 用户 | richardo.m.lu |
| VS Code | 1.141.2（x64），安装于 `D:\Microsoft VS Code`；应用载荷在**版本化子目录**中，现为 `D:\Microsoft VS Code\16507d91be\resources\app\`（2026-10-14 由 1.141.0 更新而来，旧目录 `2a59476c9b` 已被清除） |
| 用户配置 | `%APPDATA%\Code\User\`（settings.json、mcp.json、chatLanguageModels.json） |
| 默认终端 | Git Bash（`C:\Program Files\Git\bin\bash.exe`）；另有 Windows PowerShell 5.1 |
| Agent 宿主 | agent-host-copilotcli（DeepSeek 模型接入，见 chatLanguageModels.json） |

关键用户级设置（`%APPDATA%\Code\User\settings.json`）：

- `C_Cpp.default.compilerPath` = `D:/mingw64/bin/gcc.exe`
- `c-cpp-compile-run.c-compiler` = `D:\mingw64\bin\gcc.exe`
- 保存自动格式化：默认 Prettier，C/C++ 用 cpptools
- `chat.mcp.gallery.enabled: true`

## 2. 已安装扩展（用户级）

- 编译/构建：ms-vscode.cpptools-extension-pack（cpptools、cmake-tools、cpp-devtools 等）、formulahendry.code-runner
- Python：ms-python.python、ms-python.vscode-pylance、ms-python.debugpy、ms-python.vscode-python-envs
- 编辑体验：esbenp.prettier-vscode、yzhang.markdown-all-in-one、hediet.vscode-drawio、usernamehw.errorlens、shalldie.background、vizards.deepseek-v4-for-copilot
- 其它：mccarter.start-git-bash、中/繁语言包

> 背景插件 `shalldie.background`（3.1.0）：注入点为 `…\16507d91be\resources\app\out\vs\code\electron-browser\workbench\workbench.html`（改写该 HTML + 内联脚本，`<!-- vscode-background-start … end -->` 包裹）。
> - **VS Code 每次更新都会换掉载荷目录 → 旧补丁随旧目录消失**，须重启 VS Code 让插件重新打补丁。
> - 分区配置：`background.editor / sidebar / panel / fullscreen`；「面板（panel）」即终端所在区域（选择器 `.split-view-view>.part.panel::after`）。
> - 本地图片路径直接写**文件路径**即可（插件内部转 `vscode-file://vscode-app/…`）；**图片文件被移动/重命名时插件不报错、静默不显示**。

## 3. MCP 服务器

用户级 `%APPDATA%\Code\User\mcp.json`（全局，所有工作区通用；**新会话生效**）：

| 名称（tools 引用名） | 类型 | 说明 |
| ---- | ---- | ---- |
| `io.github.github/github-mcp-server` | HTTP | GitHub 官方 MCP（api.githubcopilot.com） |
| `io.github.upstash/context7` | HTTP | Context7 文档查询（需 Authorization 输入） |
| `memory` | stdio | 记忆之匣：`npx -y @modelcontextprotocol/server-memory`，`MEMORY_FILE_PATH=D:\memory\memory.jsonl` |
| `pylance mcp server` | HTTP | 由 Pylance 扩展提供（本地端口，自动注入） |

- 在 agent 文件（如 `gilgamesh-math-throne.agent.md`、`ranni_dark_moon_princess.md`）的 `tools` 中引用整座服务器：`'<名称>/*'`，例如 `'memory/*'`、`'io.github.upstash/context7/*'`。
- 记忆文件：`D:\memory\memory.jsonl`（JSONL 知识图谱；写入期间同级可能出现 `*.lock` 临时锁，属正常）。
- 2026-12-12 复核：`D:\memory\` 下仅存 `memory.jsonl`（约 40 KB，56 实体 / 48 关系）；此前提到的误建文件 `memory.jsonl.txt` 已不存在。
- **DSH 另有全域 MCP**：`kb-gs`（高等数学上册）、`kb-la`（线性代数第二版）教材检索，由 `deepseek-harness/default-workspace/plugins/kb-mcp` 注册；`ranni` 数学工作区即依赖此二者。VS Code 侧不自动加载，需查教材时走 `kb.exe` 命令（见 `ranni/AGENTS.md`）。

## 4. 工具链

- C：gcc 16.1.0、gdb 17.2 @ `D:\mingw64\bin\`（建议参数 `-Wall -Wextra -g -std=c11`）
- Node.js v24.21.0、npm/npx 11.19.0 @ `C:\Program Files\nodejs\`（在 Machine PATH 中）
- Python 3.14.8 @ `.venv\Scripts\python.exe`（工作区虚拟环境）
- Git 2.56.0.windows.2
- PowerShell 5.1（不支持 `&&`、`||`、`??` 等 PS7 语法）

> 沙盒提示：代理会话终端进程的 PATH 可能不含 Machine 条目（如 nodejs）。若 `node`/`npx` 报「无法识别」，先执行 `$env:Path = 'C:\Program Files\nodejs;' + $env:Path` 再调用。

## 5. 工作区结构（WYT_Notes，2026-12-12 重整）

```
WYT_Notes/
├─ README.md                       ← 全库地图
├─ environment.md                  ← 本文件
├─ .vscode/                        ← 根编辑器配置（tasks.json：gcc 默认构建任务；settings.json：Python 环境绑定、格式化）
├─ knowledge box/                  ← Obsidian 库（配置目录 .WYT_Notes）
│  ├─ 錯題本.md                    ← C 语言错题总录（1–24 条）
│  └─ C_Language/
│     ├─ Books/                    ← 教材 PDF（C Primer Plus、C语言程序设计：现代方法）
│     ├─ Code/                     ← test.c、test.drawio（+ test.exe）
│     ├─ .vscode/                  ← 仅 compilerPath
│     ├─ ACM_Preparation/          ← ACM 赛前十天集训（README、notes/、practice/、output/）
│     └─ Notes/                    ← 第1–14周笔记、inventory.md、.vscode/（tasks+launch）、output/（编译产物，已忽略）
├─ projects/                       ← 可独立执行的专案
│  ├─ dice_action_lan/             ← Python 掷骰冒险（未跟踪）
│  ├─ Tic_Tac_Toe/                 ← C 井字棋（.c + .drawio）
│  ├─ 三峡大坝播报/                ← 旅游见闻 PPT 生成器（python-pptx + assets）
│  └─ practical-problem-solving/   ← C 练习题
├─ reference/git/                  ← Git 学习笔记与速查表
├─ scripts/                        ← git-setup.ps1、steam-keepawake.ps1/.cmd
├─ agents/                         ← 代理/技能定义（菈妮卷轴、zhangxuefeng SKILL）
└─ archive/                        ← 停用散档（package.json、未命名.base、旧 README）
```

**数学已迁出**：微积分与线代笔记、教材 PDF、数学错题本已迁至 `Documents\deepseek-harness\ranni`（菈妮数学教学工作区，`AGENTS.md` 为人格与教学律法）。本库只留编程内容。

学习进度（以本人自述为准）：C 语言第 1–14 周 ✅。数学进度见 `ranni/AGENTS.md`。

## 6. C 编译与调试律法

- 根 `.vscode/tasks.json`：任务「C/C++: gcc.exe 生成活动文件」（cppbuild，gcc @ `D:/mingw64/bin`，`-g`，problemMatcher `$gcc`，默认构建组）。
- `knowledge box/C_Language/Notes/.vscode/`：同名 tasks.json + launch.json（cppdbg，gdb 17.2，`externalConsole: true`，preLaunchTask 同上）——调试用配置。
- 注意：单一文件夹工作区只读取根 `.vscode/`；`knowledge box/C_Language/**` 内的配置仅在以其为根打开或直接命令行调用时生效（参见 README「未决」）。
- Code Runner 已安装，可右键一键运行；gcc/gdb 实际版本以 `--version` 实测为准。

## 7. Git 状态（2026-12-12 重整后）

- 主仓库：`WYT_Notes`，分支 `main`，**无远程**（`git remote -v` 为空）。
- 2026-10-14 起笔记整体位于 `knowledge box/`；嵌套仓已吸收（`a564fae`）。
- 自动提交脚本：`scripts/git-setup.ps1`（以仓库根为工作目录，内部 `git add -A` 后提交；约定消息风格 `chore:` / `docs(领域):`）。
- `.gitignore` 排除：`.venv/`、编译产物（`*.exe`、`output/`、`build/` 等）、`.copilot/`、`.claude/`、`.qwen/` 等。
- 提交时若遇 CRLF 警告（`CRLF will be replaced by LF`）属正常。

## 8. 笔记约定（摘要）

- 文件名：`第N周.md`（C 语言週记）、`第N章·标题.md`（数学章节，见 `ranni`）。
- C 语言索引：`inventory.md`；错题本：`knowledge box/錯題本.md`（现象 / 正解 / 自查 三栏）。
- frontmatter 统一字段：`title / tags / date / status / chapter / textbook`。
- 公式用 LaTeX（`$行内$`、`$$独立$$`）；双链用 Obsidian 风格 `[[...]]`。

## 9. 重要路径速查

| 用途 | 路径 |
| ---- | ---- |
| 记忆之匣文件 | `D:\memory\memory.jsonl` |
| 全局 MCP 配置 | `%APPDATA%\Code\User\mcp.json` |
| 数学教学工作区（菈妮） | `Documents\deepseek-harness\ranni`（`AGENTS.md`、`notes/`、`錯題本.md`） |
| 数学教材知识库（kb / MCP） | `Documents\deepseek-harness\default-workspace`（学科 `gs` / `la`，只读） |
| 菈妮 C 语言卷轴（工作区） | `WYT_Notes\agents\ranni_dark_moon_princess.md` |
| 菈妮卷轴（代理目录） | `~\.copilot\agents\ranni_dark_moon_princess.md` |
| 吉尔伽美什卷轴（代理目录） | `~\.copilot\agents\gilgamesh-math-throne.agent.md` |
| C 编译器 / 调试器 | `D:\mingw64\bin\gcc.exe` / `D:\mingw64\bin\gdb.exe` |
| Python（venv） | `WYT_Notes\.venv\Scripts\python.exe` |
| 构建任务配置 | `WYT_Notes\.vscode\tasks.json` |
| 一键提交脚本 | `WYT_Notes\scripts\git-setup.ps1` |
