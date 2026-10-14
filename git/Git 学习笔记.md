---
title: Git 学习笔记
date: 2026-08-20
tags:
  - git
  - 教程
  - 学习笔记
aliases:
  - Git学习笔记
  - Git Notes
  - Git 教程
cssclasses:
  - wide
---

# Git 学习笔记

> [!abstract] 本笔记的定位与依据
> 本笔记是个人系统学习 Git 的自用教程，按"由浅入深、由简至繁"的顺序组织：先建立心智模型，再掌握日常操作，继而进入分支与远程协作，最后深入内部原理与工程化工具。知识范围参照 **Pro Git**（Scott Chacon 与 Ben Straub 著，git-scm.com/book，有官方中文版）、**Atlassian Git 教程**（atlassian.com/git）与 **GitHub 官方文档**（docs.github.com）所覆盖的内容体系，但全部文字、示例与结构均为本人重新撰写的学习整理，并非对上述资料的翻译或摘录。所引用的外部资料统一在 [[#20. 图形工具与推荐学习资源|第二十章]] 集中列出。
>
> 配套速查表见 [[Git/Git 速查表]]。日常操作中遇到"这条命令怎么用来着"，优先查阅速查表；需要理解"为什么这样做"，回到本笔记对应章节。

## 使用指南与学习路径

**学习约定：**

- 所有命令示例均可在本地终端直接执行，其中 `<尖括号>` 内的内容为需要替换的占位符（如 `<file>`、`<hash>`）。
- 建议创建一个专门的实验目录（如 `git-lab`）用于练习，避免在真实项目中试验危险命令。
- 每章末尾附有动手练习，建议边读边练，而非一次性通读。

**三条可选路径：**

| 目标 | 建议阅读范围 | 参考用时 |
|------|--------------|----------|
| 快速上手日常使用 | 第 2～5、7 章与第 13 章，配合速查表 | 半天 |
| 掌握分支与团队协作 | 在上一路径基础上精读第 9～14 章 | 一至两天 |
| 深入原理与工程化 | 完整阅读，重点在第 16～18 章 | 约一周 |

> [!tip] 贯穿全篇的学习原则
> 学 Git 最有效的方式是**带着问题操作**：每个概念都亲手执行一遍命令，观察 `git status` 与 `git log` 的输出变化。Git 的反馈本身就是最好的教材。

## 目录

**第一篇 · 基础篇**

1. [[#1. 版本控制与 Git 概览]]
2. [[#2. 核心心智模型：快照、三种状态与三个区域]]
3. [[#3. 安装、配置与获取帮助]]
4. [[#4. 获取仓库：git init 与 git clone]]
5. [[#5. 记录变更：add 与 commit]]
6. [[#6. 忽略与属性：.gitignore 与 .gitattributes]]
7. [[#7. 查看历史与比较差异：status、log 与 diff]]
8. [[#8. 撤销与修正：restore、reset、revert 与 reflog]]

**第二篇 · 分支与协作篇**

9. [[#9. 分支：指针模型与日常操作]]
10. [[#10. 合并与冲突处理]]
11. [[#11. 变基：线性历史的艺术]]
12. [[#12. 远程仓库与远程跟踪分支]]
13. [[#13. 推送、拉取与同步策略]]
14. [[#14. 协作工作流与 Pull Request]]

**第三篇 · 进阶篇**

15. [[#15. 集成工具箱：cherry-pick、stash、tag、bisect 与 worktree]]
16. [[#16. Git 内部原理：对象模型与引用]]
17. [[#17. 数据安全与历史重写]]
18. [[#18. 钩子、签名与仓库维护]]

**附录**

19. [[#19. 常见问题排查]]
20. [[#20. 图形工具与推荐学习资源]]

---

## 第一篇 · 基础篇：模型、仓库与日常操作

## 1. 版本控制与 Git 概览

### 1.1 为什么需要版本控制

版本控制（Version Control）解决的问题，是**文件内容随时间演变时的记录、回溯与协作**。具体而言：

- **可追溯**：每一项修改都能回答"谁、何时、改了什么、为什么改"。
- **可回退**：任何历史版本都可恢复，敢于尝试与重构。
- **可协作**：多人并行修改同一批文件而不互相覆盖，各自的工作可合并。
- **可审计**：完整的历史记录构成项目的档案，也是排查问题的线索来源。

> [!note] 版本控制不等于备份
> 版本控制的核心价值在于**有意义的变更历史**（每次修改的理由与上下文），而非单纯的文件副本堆积。因此提交的粒度与信息质量至关重要，详见 [[#5.5 提交信息规范：Conventional Commits]]。

### 1.2 版本控制系统的发展脉络

| 类型 | 代表工具 | 工作方式 | 主要局限 |
|------|---------|---------|---------|
| 本地版本控制 | RCS | 在本机记录补丁 | 无法协作 |
| 集中式（CVCS） | CVS、Subversion | 所有历史存于中央服务器，客户端只检出工作副本 | 依赖服务器在线；单点故障即全盘瘫痪 |
| 分布式（DVCS） | Git、Mercurial | 每个客户端都持有完整的仓库镜像 | 学习曲线较陡 |

分布式是 Git 的关键特性：克隆（clone）得到的不是"最新版本的副本"，而是**完整的历史数据库**。即使中央服务器损毁，任何一台克隆机器都能恢复出全部历史；绝大多数操作也因而可以在本地离线完成。

### 1.3 Git 的特点与设计目标

Git 诞生于 2005 年，由 Linus Torvalds 为 Linux 内核项目开发，其设计目标可以概括为：速度快、设计简单、对非线性开发（海量并行分支）的有力支持、完全分布式，以及胜任超大规模项目。由此衍生出四个最值得记住的特性：

1. **直接记录快照**：每次提交保存全部文件的即时状态，而非记录差异（详见 [[#2.1 快照而非差异]]）。
2. **多数操作在本地完成**：查看历史、比较差异、提交等均不依赖网络。
3. **数据完整性有保证**：所有数据以内容哈希寻址，任何篡改都会被检测到（详见 [[#16.1 内容寻址的对象数据库]]）。
4. **几乎只增不删**：一旦提交，数据便进入对象数据库，绝大多数操作只会追加数据，因此已提交的内容极难真正丢失。

---

## 2. 核心心智模型：快照、三种状态与三个区域

本章是整个教程的基础。Git 的诸多命令看似庞杂，本质都是对同一个模型的有限操作。理解该模型之后，多数命令的用途可以自行推导出来。

### 2.1 快照而非差异

传统版本控制系统（如 Subversion）以**差异（diff）**为存储单位：每个版本记录的是"相对上一版本增删了哪些行"。查看某个历史版本时，需要从起点逐层叠加补丁。

Git 则采取**快照（snapshot）**模型：每次提交保存的是该时刻全部文件的状态。若某文件没有变化，Git 不重复存储其内容，而是保留一个指向既有版本的引用（指针）。这与差异模型在存储上同样节省空间，但在**读取任意版本**时更快、更直接——不需要回放任何补丁。

> [!tip] 心智类比
> 可以把 Git 理解为一部"时光机"：每次提交都是在时间轴上烙下一个完整的存档点，随时可以取出任意存档点的全貌，也可以在存档点之间穿梭。

### 2.2 三种状态

在 Git 管理下，任一文件在任何时刻都处于以下三种状态之一：

| 状态 | 英文 | 含义 |
|------|------|------|
| 已修改 | Modified | 内容相对上次提交发生了变化，但尚未被记录 |
| 已暂存 | Staged | 修改已被标记，将纳入下一次提交 |
| 已提交 | Committed | 数据已安全存入本地数据库（仓库） |

三种状态与三个存储区域一一对应，这正是下节要讲的内容。

### 2.3 三个区域与基本数据流

| 区域 | 英文 | 存放内容 | 你的角色 |
|------|------|---------|---------|
| 工作目录 | Working Directory（又称 Working Tree） | 从仓库检出到磁盘、正在编辑的文件 | 直接修改 |
| 暂存区 | Staging Area（又称 Index，索引） | 下一次提交将包含的文件清单 | 有选择地放入 |
| 本地仓库 | Git Directory（`.git/` 目录） | 项目的完整历史与元数据 | 只读浏览 |

数据在三个区域间的流动构成 Git 最核心的流水线：

```text
工作目录 ──git add──► 暂存区 ──git commit──► 本地仓库
    ▲                                            │
    └────────── git restore / git checkout ───────┘
```

```mermaid
graph LR
    A[工作目录<br>Working Directory] -->|git add| B[暂存区<br>Staging Area / Index]
    B -->|git commit| C[本地仓库<br>Git Directory .git]
    C -.->|git restore / git checkout| A
```

### 2.4 文件的生命周期

将三种状态展开，一个文件从诞生到被跟踪，经历的生命周期如下：

```mermaid
graph LR
    A[未跟踪<br>Untracked] -->|git add| B[已暂存<br>Staged]
    B -->|git commit| C[未修改<br>Unmodified]
    C -->|编辑文件| D[已修改<br>Modified]
    D -->|git add| B
    C -->|git rm| E[已被移除]
```

其中"未跟踪（Untracked）"指仓库中从未记录过的文件；"已跟踪（Tracked）"则涵盖图中其余状态。二者是理解 `.gitignore`（见 [[#6. 忽略与属性：.gitignore 与 .gitattributes|第六章]]）与 `git clean`（见 [[#8.6 git clean：清理未跟踪文件]]）行为的关键区分。

### 2.5 暂存区存在的意义

初次接触 Git 的人常问：为什么提交之前要多一道 `git add`？暂存区的价值在于**提交粒度的自由**：

- 一次工作会话往往混杂多种逻辑改动（如一个 bug 修复加一个功能）。暂存区允许只挑选其中一部分进入本次提交，其余留待下次。
- 借助 `git add -p` 甚至可以**按行块**挑选，把同一个文件内的多处改动拆入不同提交（见 [[#5.3 精确暂存：git add -p]]）。
- 提交历史因此保持"小而清晰"，每个提交只表达一件事，这正是高质量历史的前提。

### 2.6 动手练习：建立直觉

```bash
mkdir git-lab && cd git-lab     # 建立实验目录
git init                        # 初始化仓库（机制见第 4 章）
git status                      # 观察输出：当前位于哪条分支、有哪些未跟踪文件
```

> [!tip] 养成习惯
> `git status` 是使用频率最高的命令。任何操作前后运行它，都能立刻得知自己"身处哪个区域、下一步该做什么"。

---

## 3. 安装、配置与获取帮助

### 3.1 安装与验证

```bash
git --version        # 验证是否安装成功，输出形如：git version 2.45.0
```

- **Windows**：安装 Git for Windows（git-scm.com/downloads），自带 Git Bash 终端。
- **macOS**：安装 Xcode Command Line Tools（`xcode-select --install`）或 `brew install git`。
- **Linux**：使用发行版包管理器，如 `apt install git` / `dnf install git`。

### 3.2 配置的三个层级与优先级

Git 的配置按作用范围分为三个层级，每层对应一个配置文件：

| 层级 | 选项 | 配置文件位置 | 作用范围 |
|------|------|-------------|---------|
| 系统级 | `--system` | `/etc/gitconfig`（Windows 为安装目录下 `etc\gitconfig`） | 本机所有用户 |
| 全局级 | `--global` | `~/.gitconfig` 或 `~/.config/git/config` | 当前用户的所有仓库 |
| 仓库级 | `--local`（默认） | 当前仓库 `.git/config` | 仅当前仓库 |

读取时遵循**就近优先**：仓库级 > 全局级 > 系统级。

```bash
git config --list                    # 列出当前所有生效配置
git config user.name                 # 查询某个具体配置
git config --show-origin user.name   # 同时显示该配置来自哪个文件
```

### 3.3 必要配置项

```bash
git config --global user.name "你的名字"          # 提交署名，必配
git config --global user.email "you@example.com"  # 提交署名，必配
git config --global core.editor "code --wait"     # 提交信息的默认编辑器
git config --global init.defaultBranch main       # 新仓库默认分支名改为 main
```

> [!important] 身份配置是提交的前提
> 每次提交都会永久记录作者与邮箱。未配置身份时 Git 将拒绝提交并提示 `Please tell me who you are`（见 [[#19.2 错误速查：配置与提交类]]）。

Windows 用户通常还需处理以下两项：

```bash
git config --global core.autocrlf true    # 检出时转换为 CRLF、提交时转换为 LF
git config --global core.quotepath false  # 让中文文件名在输出中正常显示
```

> [!note] autocrlf 的替代方案
> `core.autocrlf` 是全局的"一刀切"设置，团队协作时更推荐用 `.gitattributes` 按文件类型精确声明换行符策略（见 [[#6.3 .gitattributes：按路径定制行为]]），并可取代 autocrlf。

### 3.4 别名：提升操作效率

```bash
git config --global alias.st status
git config --global alias.co checkout
git config --global alias.br branch
git config --global alias.lg "log --oneline --graph --all"
git config --global alias.last "log -1 HEAD"
```

此后 `git lg` 即等价于 `git log --oneline --graph --all`。别名同样写入 `~/.gitconfig`，可直接编辑该文件维护。

### 3.5 获取帮助：git help 与 -h

Git 内建了完整的手册，善用它们是自学的捷径：

```bash
git help <命令>      # 打开该命令的完整手册页（如 git help rebase）
git <命令> -h        # 在终端直接输出简短的选项摘要（如 git rebase -h）
```

> [!tip] 官方文档
> 完整的命令参考与各配置项说明见 git-scm.com/doc；权威参考书《Pro Git》见 [[#20.2 推荐学习资源]]。

### 3.6 动手练习

```bash
git config --global user.name "你的名字"
git config --global user.email "你的邮箱"
git config --global --list        # 确认配置已生效
git help commit                   # 浏览 commit 的手册页，感受文档结构
```

---

## 4. 获取仓库：git init 与 git clone

获取一个 Git 仓库有两种途径：从零创建，或复制既有仓库。

### 4.1 git init：从零创建仓库

```bash
git init               # 当前目录成为仓库
git init my-project    # 新建目录 my-project 并使其成为仓库
git init -b main       # 同时指定初始分支名
```

该命令在当前目录创建隐藏的 `.git/` 目录，用于存放全部版本数据。**执行后目录本身即成为仓库**，原有文件不会被动过，只是处于未跟踪状态，等待首次 `git add`。

### 4.2 git clone：复制既有仓库

```bash
git clone <url>            # 克隆到与仓库同名的目录
git clone <url> my-dir     # 克隆到指定目录
git clone -b <分支> <url>  # 只检出指定分支
```

克隆并非简单的文件复制，而是**完整镜像**：全部历史、所有分支与标签都会下载到本地。克隆完成后 Git 自动完成三件事：建立名为 `origin` 的远程、创建本地 `main` 分支并检出、将 `main` 与 `origin/main` 建立跟踪关系（见 [[#12.5 克隆建立的关联关系]]）。

### 4.3 浅克隆与单分支克隆

对于仅需最新代码、不在意历史的场景（如持续集成的一次性构建），可用浅克隆减少下载量：

```bash
git clone --depth 1 <url>         # 仅下载最近一次提交（浅克隆）
git clone --single-branch <url>   # 仅下载默认分支
```

> [!warning] 浅克隆的局限
> 浅克隆的历史不完整，之后执行 `git log` 只能看到很少记录；若需要完整历史，可用 `git fetch --unshallow` 补全。

### 4.4 .git 目录一瞥

`.git/` 是仓库的核心，其结构大致如下：

```text
.git/
├── HEAD            # 指向当前所在分支的符号引用
├── index           # 暂存区（索引）的内容
├── config          # 本仓库的配置
├── hooks/          # 钩子脚本（见 18.1）
├── objects/        # 对象数据库：全部快照与提交
└── refs/           # 引用：分支、标签、远程跟踪分支的指针
```

> [!note] 先留印象，后究原理
> 这里只需知道 `.git` 存放着仓库的全部数据即可。各组成部分的机制将在 [[#16. Git 内部原理：对象模型与引用|第十六章]] 详述。

### 4.5 动手练习

```bash
mkdir local-repo && cd local-repo
git init -b main
ls -a                # 观察 .git 目录已出现
git status           # 确认：位于 main 分支，尚无提交
```

---

## 5. 记录变更：add 与 commit

### 5.1 首次提交的标准流程

```bash
echo "# 我的项目" > README.md     # 1. 创建文件（此时为未跟踪状态）
git add README.md                # 2. 加入暂存区
git commit -m "feat: 添加 README" # 3. 提交，进入历史
```

> [!note] 提交记录了哪些信息
> 一次提交包含：**内容快照**（指向一棵目录树的指针）、**作者与提交者信息**、**提交说明**、**父提交**（首次提交除外）。其中作者信息来自 [[#3.3 必要配置项]] 的 `user.name` 与 `user.email`。

提交前建议用 `git diff --cached` 复查将要提交的内容（见 [[#7.5 git diff：三类比较]]），避免误提交。也可以用 `git commit -v`，在编辑器中边写提交信息边查看差异。

### 5.2 git add 的三个变体：. 、-A 与 -u

三个常见写法行为不同，须加以区分：

| 命令 | 作用范围 | 行为 |
|------|---------|------|
| `git add .` | 当前目录及子目录 | 暂存**新增与修改**的文件（不含删除） |
| `git add -A` | 整个仓库 | 暂存**新增、修改与删除**（任意位置） |
| `git add -u` | 整个仓库 | 仅暂存**已跟踪文件**的修改与删除 |

> [!important] add 记录的是"那一刻"的内容
> `git add` 保存的是执行时刻的文件快照。若 add 之后又修改了同一文件，新的修改仍停留在工作目录，需要**再次 add** 才会进入暂存区。`git status` 会如实显示这种"既已暂存又有新修改"的状态。

### 5.3 精确暂存：git add -p

当一次修改混杂了多个逻辑任务时，可用交互式命令**按行块（hunk）**挑选暂存内容：

```bash
git add -p <file>
# 每个行块将依次询问处理方式，常用选项：
#   y 暂存此块    n 跳过此块    s 进一步拆分    e 手动编辑    q 退出
```

> [!tip] 典型场景
> 同时完成了一个 bug 修复和一个新功能，希望拆成两次提交：先用 `git add -p` 挑出修复相关的行提交，再提交功能部分。配合"一次提交只做一件事"的原则（见 [[#5.5 提交信息规范：Conventional Commits]]），历史将格外清晰。

### 5.4 文件操作：git mv 与 git rm

对已跟踪文件的移动与删除也应经由 Git 记录：

```bash
git mv old-name.txt new-name.txt   # 重命名并自动暂存
git rm obsolete.txt                # 删除文件并自动暂存删除
git rm --cached file.txt           # 仅移出版本控制，文件本身保留在磁盘
```

> [!tip] Git 对重命名的检测
> Git 不显式记录"重命名"事件，而是事后通过**内容相似度**推断：删除一个文件、新增一个相似文件会被识别为重命名（`git log --follow <file>` 可跨越重命名追溯文件历史）。因此日常使用 `git mv` 的意义在于保证操作被正确暂存，而非记录特殊信息。

### 5.5 提交信息规范：Conventional Commits

提交信息是写给未来读者（包括几个月后的自己）的历史档案。社区最广泛采用的规范是 **Conventional Commits**（约定式提交）：

```text
<类型>(<范围>): <摘要>

<可选的正文，说明"为什么"而非"是什么">
```

| 类型 | 用途 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat: 支持用户登录` |
| `fix` | 缺陷修复 | `fix(parser): 修复空行导致的解析失败` |
| `docs` | 仅文档变更 | `docs: 补充部署说明` |
| `style` | 格式调整（不影响逻辑） | `style: 统一缩进为 2 空格` |
| `refactor` | 重构（不改行为） | `refactor: 拆分过长的处理函数` |
| `test` | 测试相关 | `test: 补充边界条件用例` |
| `chore` | 构建、依赖等杂务 | `chore: 升级依赖至 2.0` |

```bash
git commit -m "feat: 支持用户登录"                     # 单行即可
git commit -m "fix(parser): 修复空行解析" -m "此前空行会被当作 EOF 处理"  # 标题 + 正文
```

> [!tip] 规范的实际收益
> 类型前缀使 `git log --oneline` 自动成为可读的变更日志；GitHub 等平台还能据此生成 Release Notes；检索时可按 `--grep="^feat"` 过滤。务必让摘要说明"改了什么"，让正文说明"为什么改"。

### 5.6 跳过暂存区：git commit -a

```bash
git commit -am "fix: 修正文档链接"   # 等价于 git add -u 之后 commit
```

> [!warning] 两个限制
> 1. `-a` 只自动暂存**已跟踪文件**的修改与删除，**新文件仍需先 `git add`**。
> 2. 它会绕过对暂存内容的逐项检查，协作场景下建议仍以 `git add` + `git diff --cached` 的显式流程为主。

### 5.7 动手练习

```bash
echo "# 练习仓库" > README.md
git add README.md && git commit -m "feat: 初始化 README"
echo "第二行" >> README.md
git status                        # README 应为"已修改未暂存"
git diff                          # 观察本次改动
git commit -am "docs: 补充说明"
echo "新文件" > notes.txt
git add notes.txt && git commit -m "feat: 添加笔记文件"
git log --oneline                 # 应看到三条提交，信息一目了然
```

---

## 6. 忽略与属性：.gitignore 与 .gitattributes

并非所有文件都应进入版本控制：编译产物、依赖目录、本地配置与密钥一旦入库，会污染历史、增大仓库体积，甚至造成泄密。`.gitignore` 与 `.gitattributes` 是管理"哪些文件如何被对待"的两份仓库级清单。

### 6.1 .gitignore 的规则语法

在仓库根目录创建 `.gitignore`，每行一条规则，遵循 glob 模式：

```gitignore
# 井号开头为注释，空行被忽略
node_modules/        # 结尾带 / ：忽略同名目录
*.log                # * 通配任意字符：忽略所有 .log 文件
build                # 不带 / ：匹配任意层级的同名文件或目录
/build/              # 开头带 / ：仅锚定仓库根目录下的 build
*.env                # 忽略所有 .env 文件
!.env.example        # ! 取反：此文件不被忽略（例外规则）
docs/**/temp.txt     # ** 匹配任意层级目录
```

关键规则：

- 规则只对**未跟踪**文件生效。已被跟踪的文件即使匹配规则也仍会被继续跟踪，需要 `git rm --cached` 移出（见 [[#19.5 重点场景详解]]）。
- 取反规则 `!` 的前提是**其父目录未被整体忽略**——父目录被忽略后，无法只对其内部文件取反。
- `.gitignore` 本身通常会被提交入库，从而在团队内共享同一套忽略规则。

### 6.2 全局忽略与模板仓库

```bash
git config --global core.excludesfile ~/.gitignore_global   # 对所有仓库生效的忽略文件
```

> [!tip] 现成模板
> GitHub 维护了各语言与框架的 `.gitignore` 模板库（github.com/github/gitignore），初始化项目时可直接取用。

### 6.3 .gitattributes：按路径定制行为

`.gitattributes` 为**匹配路径的文件**声明属性，控制 Git 对这些文件的处理方式。与 `.gitignore` 的"非黑即白"不同，它实现的是**行为定制**：

| 属性 | 作用 |
|------|------|
| `text` / `eol=lf` / `eol=crlf` | 声明文本文件并规定换行符，跨平台统一（优于全局 autocrlf） |
| `binary` | 声明二进制文件，diff 中不再输出乱码 |
| `filter=lfs diff=lfs merge=lfs` | 交由 Git LFS 管理（见 [[#18.4 Git LFS：大文件支持]]） |
| `export-ignore` | `git archive` 打包时排除（见 [[#18.5 其他实用工具：archive、bundle 与 notes]]） |
| `linguist-vendored` | 提示 GitHub 在语言统计中忽略（如第三方库目录） |

```gitattributes
*.sh     text eol=lf        # 脚本统一使用 LF，避免在 Windows 上执行出错
*.png    binary             # 图片按二进制处理
*.psd    filter=lfs diff=lfs merge=lfs -text   # 设计稿交由 LFS 管理
```

> [!note] 匹配优先级
> 同一文件匹配多行规则时，**后写者覆盖先写者**；`!` 前缀可否定某个属性。

### 6.4 忽略相关的常用命令

```bash
git check-ignore -v <file>   # 查明某文件被哪条规则忽略
git status --ignored         # 列出所有被忽略的文件
git add -f <file>            # 强制添加被忽略的文件（慎用）
git rm --cached <file>       # 停止跟踪但保留磁盘文件（通常随后写入 .gitignore）
```

### 6.5 动手练习

```bash
printf "node_modules/\n*.log\n" > .gitignore
git add .gitignore && git commit -m "chore: 添加忽略规则"
mkdir node_modules && touch node_modules/x.js
git status                     # node_modules 不应出现在未跟踪列表中
git check-ignore -v node_modules/x.js   # 验证是哪条规则生效
```

---

## 7. 查看历史与比较差异：status、log 与 diff

提交只是起点。Git 真正的日常价值，在于高效地**查看**仓库里发生了什么。

### 7.1 git status：最常用的命令

`git status` 汇总了三个区域的状态：

```text
Changes to be committed:          # 已暂存：将进入下次提交
    modified:   README.md
Changes not staged for commit:    # 已修改未暂存：仍在工作目录
    modified:   src/main.py
Untracked files:                  # 未跟踪：仓库从未记录
    notes.txt
```

`-s` 输出简短格式，左侧一列表示暂存区状态、右侧一列表示工作目录状态：

```bash
git status -s
# MM README.md   → 暂存区有修改，且 add 之后又有新修改
# ?? notes.txt   → 未跟踪
# A  new.md      → 新增且已暂存
```

### 7.2 git log：查看提交历史

```bash
git log                      # 完整历史（按时间倒序）
git log --oneline            # 每提交一行，最常用
git log --oneline --graph --all   # 全部分支的图形化历史
git log -3                   # 只看最近 3 条
git log --stat               # 附带每提交的改动文件统计
git log -p                   # 附带每提交的完整差异
git log --oneline --author="名字"   # 按作者过滤
```

### 7.3 git log：过滤与格式化

```bash
git log --since="2 weeks ago" --until="yesterday"   # 时间范围
git log --grep="登录"                                # 按提交信息搜索
git log --merges / --no-merges                       # 只看合并提交 / 排除合并提交
git log --oneline -- <file>                          # 只看某文件的历史（高频）
git log --follow -- <file>                           # 跨重命名追溯文件历史
git log -S "关键词"          # 定位"某字符串被新增或删除"的提交
git log -G "正则"            # 按差异内容匹配（比 -S 更精细）
```

> [!tip] 设置专属别名
> `git config --global alias.lg "log --oneline --graph --all"`，此后 `git lg` 一行命令纵览全局历史。

如需自定义输出格式，使用 `--pretty=format:` 配合占位符，例如：

```bash
git log --pretty=format:"%h %an %ar %s"   # 短哈希、作者、相对时间、摘要
```

### 7.4 git show、shortlog 与 describe

```bash
git show <hash>            # 查看某提交的详情（信息 + 差异）
git show v1.0.0            # 查看某标签指向的提交（标签见 15.3）
git shortlog -sn           # 按作者统计提交数量（贡献概览）
git describe --tags        # 描述当前提交距最近标签的距离
# 输出形如 v1.0.0-4-g9ab3cde：即 v1.0.0 之后第 4 个提交，哈希 9ab3cde
```

`git describe` 常用于构建系统自动生成版本号，值得知晓。

### 7.5 git diff：三类比较

`git diff` 比较的是**两个快照**，其行为随参数不同而对应三个区域的组合：

| 命令 | 比较对象 | 用途 |
|------|---------|------|
| `git diff` | 工作目录 vs 暂存区 | 查看尚未 add 的改动 |
| `git diff --cached`（同 `--staged`） | 暂存区 vs 上次提交 | 复查将要提交的内容 |
| `git diff HEAD` | 工作目录 vs 上次提交 | 查看全部未提交改动 |

还可跨提交或跨分支比较：

```bash
git diff <hash1> <hash2>       # 两个提交之间
git diff main..feature         # 两个分支之间
git diff v1.0.0 -- src/        # 某标签相对当前，限定目录
```

### 7.6 读懂统一差异格式

```text
diff --git a/README.md b/README.md
--- a/README.md        # 旧版本（a）
+++ b/README.md        # 新版本（b）
@@ -1,3 +1,4 @@        # 块头：旧版第 1 行起共 3 行；新版第 1 行起共 4 行
 # 我的项目
 第二行
+新增的第三行          # + 为新增行
-被删除的内容          # - 为删除行
```

以空格开头的行为上下文行，用于帮助定位。习惯阅读该格式后，`git log -p` 与代码审查都将变得直观。

### 7.7 git diff 的常用选项

```bash
git diff --stat                # 只看统计摘要（文件、增删行数）
git diff --name-only           # 只列出发生变化的文件名
git diff --word-diff           # 按单词粒度高亮差异（对文档/中文内容友好）
git diff --color-words         # 单词粒度的简洁着色输出
git diff -- README.md          # 限定只看某文件（-- 之后为路径）
```

### 7.8 git grep：检索代码与历史

```bash
git grep "登录"              # 在当前工作目录的所有已跟踪文件中搜索
git grep "登录" v1.0.0       # 在历史版本（提交/标签/分支）中搜索
git grep -n -i "TODO"        # 带行号、忽略大小写
```

> [!tip] 相比系统 grep 的优势
> `git grep` 只搜索**已跟踪**的文件，天然排除构建产物，且可直接在任意历史版本中检索——排查"这个函数何时被删除"时尤其高效。

### 7.9 动手练习

```bash
echo "新段落" >> README.md
git diff                       # 工作目录 vs 暂存区：应看到新段落
git add README.md
git diff --cached              # 暂存区 vs 上次提交
git commit -m "docs: 补充段落"
git log --oneline -- README.md # 该文件的完整历史
git show HEAD --stat           # 最近一次提交的统计
git blame README.md            # 逐行查看每一行的提交来源
```

> [!note] git blame 的用途
> `git blame <file>` 为文件每一行标注"引入它的提交与作者"，是定位问题来源的常用手段。界面中通常以 `作者 时间 行内容` 呈现，配合 IDE 的 Git 集成体验更佳。

---

## 8. 撤销与修正：restore、reset、revert 与 reflog

操作失误是常态，Git 的价值在于"几乎一切都能挽回"。撤销的关键是**先定位内容所在的区域**，再选择对应的命令——这是本章的核心方法。

### 8.1 撤销地图：按区域选择命令

| 意图 | 所在区域 | 命令 | 是否改写历史 |
|------|---------|------|-------------|
| 丢弃对某文件的未暂存修改 | 工作目录 | `git restore <file>` | 否 |
| 取消暂存，改动退回工作目录 | 暂存区 | `git restore --staged <file>` | 否 |
| 从指定提交恢复某文件 | 任意 | `git restore --source=<commit> <file>` | 否 |
| 撤销提交，改动留在暂存区 | 提交 | `git reset --soft HEAD~1` | 是（仅本地） |
| 撤销提交，改动退回工作目录 | 提交 | `git reset HEAD~1` | 是（仅本地） |
| 撤销提交并丢弃改动 | 提交 | `git reset --hard HEAD~1` | 是（仅本地） |
| 修正上一次提交的信息或内容 | 提交 | `git commit --amend` | 是（仅本地） |
| 撤销**已发布**的提交 | 公共历史 | `git revert <hash>` | 否（追加新提交） |
| 删除未跟踪文件 | 工作目录 | `git clean -f` | 否（但不可恢复） |
| 找回"丢失"的提交 | 引用日志 | `git reflog` + `reset` | 否（恢复动作） |

> [!danger] 总原则
> **尚未推送的提交**可自由改写（reset、amend、rebase）；**已推送到公共分支的提交**只能追加式撤销（revert），否则会破坏他人工作的基础。详见 [[#11.6 黄金法则：不重写公共历史]]。

### 8.2 git restore：撤销工作目录与暂存区

```bash
git restore README.md              # 用暂存区（或 HEAD）覆盖工作目录，丢弃未暂存修改
git restore .                      # 恢复当前目录全部文件
git restore --staged README.md     # 取消暂存：文件退回工作目录，内容不变
git restore --source=HEAD~1 README.md   # 从指定提交恢复该文件（不影响其他文件）
```

> [!warning] restore 丢弃的改动不可找回
> 尚未提交的改动从未进入对象数据库，一旦用 `git restore` 覆盖便无法恢复。执行前请确认：这些改动是否真的不再需要？

### 8.3 git reset：三种模式详解

`git reset` 的本质是**移动当前分支指针（以及 HEAD）到指定提交**，并按模式决定是否同步调整暂存区与工作目录：

```text
git reset --soft  <commit>   → 仅移动指针；差异留在暂存区
git reset --mixed <commit>   → 移动指针 + 重置暂存区；差异留在工作目录（默认模式）
git reset --hard  <commit>   → 移动指针 + 重置暂存区 + 覆盖工作目录（最危险）
```

```bash
git reset HEAD~1              # mixed（默认）：撤销提交，改动退回工作目录
git reset --soft HEAD~1       # soft：撤销提交，改动保留在暂存区（可直接重新提交）
git reset --hard HEAD~1       # hard：撤销提交并丢弃全部相关改动
```

> [!danger] 使用 --hard 之前
> `--hard` 会同时清空暂存区与工作目录中所有未提交内容，且这些内容**无法通过 reflog 找回**（reflog 只记录提交的移动，不记录未提交的改动）。务必三思，或先 `git stash`（见 [[#15.2 stash：临时保存未完成的工作]]）。

两个易混淆点：

- `git reset <commit>` 与 `git reset -- <file>` 语义不同：带路径的写法不移动指针，只把文件从暂存区撤下（类似 `git restore --staged`）。**不要**用 `git reset --hard <commit> <file>` 这类写法。
- Git 在执行 reset / merge 等操作时会把原位置记录在 `ORIG_HEAD` 中。执行过一次 `reset --hard` 后若反悔，可用 `git reset --hard ORIG_HEAD` 回退。

### 8.4 git commit --amend：修正上一次提交

```bash
git add 遗漏的文件            # 若需补充内容
git commit --amend -m "修正后的提交信息"   # 改写信息（或补充内容后一起修正）
```

> [!warning] amend 的本质是"替换"
> amend 并非修改原提交，而是**生成一个全新的提交对象替换指针**。因此它同样只适用于尚未推送的提交；推送后的 amend 等价于改写公共历史。

### 8.5 git revert：安全地撤销已发布提交

`git revert` 生成一个**反向提交**，抵消目标提交的改动，历史向前追加而非回退：

```bash
git revert <hash>          # 撤销指定提交
git revert HEAD            # 撤销最近一次提交
git revert --no-commit <hash>   # 只把反向改动放入暂存区，检查后再提交
```

```text
撤销前：C1 ─ C2 ─ C3 ─ C4
                      │ git revert C3
撤销后：C1 ─ C2 ─ C3 ─ C4 ─ C4'（内容等于 C2 时的状态）
```

> [!tip] revert 与 reset 的选择
> - 提交**未推送**：用 `reset`，干净利落；
> - 提交**已推送**：用 `revert`，不破坏他人历史。
> 连续撤销多个提交时，按**从新到旧**的顺序逐个 revert，可减少冲突。

### 8.6 git clean：清理未跟踪文件

`git restore` 只管已跟踪文件；未跟踪的新文件需用 `git clean`：

```bash
git clean -n         # 预演：列出将被删除的文件（务必先执行）
git clean -f         # 删除未跟踪文件
git clean -fd        # 连同未跟踪目录一起删除
git clean -fdx       # 连被忽略的文件也删除（极其危险）
```

> [!danger] clean 不可恢复
> 被删除的文件不经过任何"回收站"机制。安全习惯永远是先 `-n` 核对清单，再决定是否执行。

### 8.7 git reflog：最后的安全网

引用日志（reflog）记录了**本地 HEAD 与分支指针的每一次移动**，包括被 reset、amend、rebase 改写掉的那些提交：

```bash
git reflog                     # 形如：9ab3cde HEAD@{0}: commit: ...
git reflog --date=iso          # 显示每次移动的绝对时间
```

找回"丢失"提交的标准流程：

```bash
git reflog                              # 1. 找到目标提交的哈希
git reset --hard <hash>                 # 2. 回到该提交（直接复位）
# 或更稳妥的方式：先为它建立分支再查看
git switch -c rescue <hash>             # 3. 建立新分支保留现场，确认无误后再合并
```

> [!note] 两个重要边界
> - reflog 只记录**本地**操作，`git log` 看不到的提交 reflog 也能看到；但克隆仓库不会带来原机器的 reflog。
> - 条目有保留期限（默认可达条目约 90 天、不可达条目约 30 天），超期将被 `git gc` 清除。丢失提交后应尽快处理。

### 8.8 动手练习

```bash
echo "临时内容" >> README.md
git restore README.md             # 丢弃未暂存修改
git log --oneline                 # 记下最新提交
echo "新内容" >> README.md
git add README.md
git reset HEAD~1                  # mixed 撤销：改动退回工作目录
git status                        # 观察 README 处于"已修改未暂存"
git reflog                        # 观察刚才的 reset 动作被记录
git reset --hard ORIG_HEAD        # 恢复被撤销的提交
git log --oneline                 # 确认提交已回来
```

### 8.9 本章要点

- 撤销前先问：**内容在哪个区域？是否已经推送？** 前者决定命令，后者决定可否改写历史。
- 未推送的提交随意改（reset / amend / rebase）；已推送的提交用 revert。
- reflog 是本地操作的安全网；未提交的工作目录改动不在任何安全网之内。

---

## 第二篇 · 分支与协作篇：Git 的核心竞争力

## 9. 分支：指针模型与日常操作

分支是 Git 区别于其他版本控制系统的核心能力，也是理解后续所有协作内容的前提。

### 9.1 分支的本质：一个可移动的指针

Git 的分支不是"代码的副本"，而是一个**指向某次提交的可移动指针**：

```text
main ──► C3      ← 分支指针指向最新提交
          ▲
         HEAD    ← HEAD 指向当前所在的分支
```

创建分支只意味着新增一个指针，成本几乎为零；在新分支上提交时，该分支指针随之前进，其他分支不受影响。正因如此，Git 鼓励"随时为任何想法创建分支"的工作方式。

```mermaid
gitGraph
    commit id: "C1"
    commit id: "C2"
    branch feature
    checkout feature
    commit id: "C3"
    checkout main
    commit id: "C4"
```

### 9.2 基本操作：创建、切换与删除

```bash
git branch                     # 列出本地分支（* 标记当前分支）
git branch <name>              # 创建分支（不切换）
git switch <name>              # 切换到已有分支
git switch -c <name>           # 创建并切换（推荐）
git branch -d <name>           # 删除已合并的分支
git branch -D <name>           # 强制删除未合并的分支（改动将丢失，慎用）
git branch -m <新名>           # 重命名当前分支
```

> [!note] switch 与 checkout 的分工
> 旧版 Git 用 `git checkout <branch>` 切换分支，该命令还承担"恢复文件"的职责（旧写法 `git checkout -- <file>`），语义混杂。自 Git 2.23 起推荐使用语义更清晰的 `git switch`（切分支）与 `git restore`（恢复文件）。本笔记统一采用新命令。

### 9.3 查看与清理分支

```bash
git branch -v              # 列出各分支指向的提交
git branch -vv             # 额外显示与上游分支的领先/落后关系
git branch --merged        # 已合并进当前分支的分支（可安全删除）
git branch --no-merged     # 尚未合并的分支（删除需 -D 并确认）
```

> [!tip] 清理策略
> 合并完成后及时用 `git branch --merged` 找出"已完成使命"的分支并删除，保持 `git branch` 输出清爽。团队约定"分支合入即删除"可显著减少混乱。

### 9.4 游离 HEAD 状态

当 HEAD 直接指向某次提交（而非某个分支）时，即进入**游离 HEAD（detached HEAD）**状态。典型触发方式：`git checkout <hash>`、`git checkout <tag>`、检出远程跟踪分支（见 [[#12.3 远程跟踪分支：origin/main 是什么]]）。

```text
游离前：HEAD ──► main ──► C3
游离后：HEAD ──► C1      （main 仍指向 C3）
```

此时的新提交不受任何分支保护，一旦切换到其他分支，这些提交便只能依靠 reflog 找回。正确处置方式：

```bash
git switch -c 新分支名    # 若想基于此处继续开发，先建立分支
git switch main           # 或仅浏览后返回原分支
```

### 9.5 切换分支的机制与限制

切换分支时，Git 会把工作目录**整体替换为目标分支指向的快照**：目标分支不存在的文件被删除，不同的文件被改写。因此：

- 未提交的改动会"跟随"切换移动——它们属于工作目录而非分支；
- 若未提交改动与目标分支内容冲突，切换将被拒绝，提示 `local changes would be overwritten`。

> [!tip] 切换被拒绝时的处置
> 先将改动处理掉再切换：提交它（`git commit`），或临时保存它（`git stash`，见 [[#15.2 stash：临时保存未完成的工作]]）。

### 9.6 动手练习

```bash
git switch -c experiment
echo "实验内容" > exp.txt
git add exp.txt && git commit -m "feat: 实验功能"
git switch main
ls                               # exp.txt 已不在工作目录
git switch experiment
ls                               # exp.txt 重新出现
git switch main
git branch --merged              # experiment 尚未合并，应出现在 --no-merged
git branch -d experiment         # 因未合并而删除失败，改用 -D 观察警告
git branch -D experiment
```

---

## 10. 合并与冲突处理

分支的价值最终要通过**整合**兑现。`git merge` 是整合两条分支历史的命令。

### 10.1 快进合并

若目标分支（如 `main`）在分叉后没有产生新提交，合并时 Git 只需把指针**直接前移**到被合并分支的位置，历史保持直线，此即**快进合并（fast-forward）**：

```mermaid
gitGraph
    commit id: "C1"
    commit id: "C2"
    branch feature
    checkout feature
    commit id: "C3"
    checkout main
    merge feature
```

```bash
git merge feature             # 满足条件时自动快进
git merge --ff-only feature   # 强制只允许快进，不能快进则报错退出（安全性高）
```

### 10.2 三方合并与合并提交

当两条分支在分叉后**各有新提交**时，Git 执行**三方合并（three-way merge）**：以两条分支的**合并基准（merge base，即共同祖先）**为参照，综合三方内容生成一个**合并提交（merge commit）**。合并提交有两个父提交，因此历史图中呈现分叉再汇合的结构：

```mermaid
gitGraph
    commit id: "C1"
    commit id: "C2"
    branch feature
    checkout feature
    commit id: "C3"
    checkout main
    commit id: "C4"
    merge feature id: "M"
```

```bash
git merge feature                 # 无法快进时自动生成合并提交
git merge --no-ff feature         # 即使可快进也强制生成合并提交
```

> [!note] 何时使用 --no-ff
> 快进合并让分支的存在"消失"在直线历史中；`--no-ff` 保留合并提交，使"某功能是作为一个整体并入的"这一事实可被追溯。团队若希望 `git log --graph` 能看出功能边界，可约定使用 `--no-ff`。

### 10.3 合并的常用选项

| 选项 | 行为 | 适用场景 |
|------|------|---------|
| `--ff-only` | 仅允许快进，否则拒绝合并 | 希望历史严格线性时 |
| `--no-ff` | 强制生成合并提交 | 保留功能分支痕迹 |
| `--squash` | 把对方改动并入暂存区，**不生成合并提交** | 想线性历史又不想逐个提交 |
| `-X ours` / `-X theirs` | 冲突时自动取某一侧内容 | 需谨慎：会静默丢弃另一侧改动 |
| `-s ours` | 仅记录合并结果，丢弃对方全部改动 | 标记"该分支作废"时 |

> [!warning] --squash 的代价
> `--squash` 之后由你手动提交一次，历史变为直线，但**丢失了"这些改动来自哪条分支"的关联信息**，事后难以追溯。

### 10.4 冲突是如何产生的

当两条分支**修改了同一文件的同一区域、且内容不同**，Git 无法自动决定取舍，便暂停合并并报告冲突（conflict）。冲突并非错误，而是 Git 在请求人来做决策。

```text
Auto-merging README.md
CONFLICT (content): Merge conflict in README.md
Automatic merge failed; fix conflicts and then commit the result.
```

冲突文件中会插入标记，`<<<<<<<` 至 `=======` 之间为当前分支（HEAD）的内容，`=======` 至 `>>>>>>>` 之间为被合并分支的内容：

```text
<<<<<<< HEAD
这是 main 分支的版本
=======
这是 feature 分支的版本
>>>>>>> feature
```

### 10.5 解决冲突的标准流程

```bash
git status                       # 1. 查看冲突文件清单（显示为 both modified）
# 2. 打开冲突文件，保留期望的内容，删除全部 <<<<<<< ======= >>>>>>> 标记
git add <冲突文件>                # 3. 标记冲突已解决
git commit                       # 4. 完成合并提交（信息已自动生成，可直接确认）
```

> [!tip] 借助图形界面
> VS Code、JetBrains 等 IDE 提供"接受当前 / 接受传入 / 接受两者"的直观按钮；`git mergetool` 可启动第三方可视化合并工具。初学者建议先手写解决几次，理解标记含义后再使用工具。

### 10.6 中止合并：安全退出

若冲突过于复杂，或合并本身是个错误决定，可随时全身而退：

```bash
git merge --abort          # 放弃合并，恢复合并前状态（改动不丢失）
git rebase --abort         # 放弃变基（见 11.5）
git cherry-pick --abort    # 放弃挑选（见 15.1）
```

> [!tip] 判断状态
> 处于合并中途时 `git status` 会显示 `You have unmerged paths` 或提示存在 MERGE_HEAD。此时无法进行新的提交/合并，须先完成或中止当前合并。

### 10.7 rerere：自动复用冲突解决方案

`rerere`（reuse recorded resolution）会**记住**你解决过的冲突，之后遇到相同冲突时自动应用旧方案：

```bash
git config --global rerere.enabled true   # 全局启用
```

> [!tip] 适用场景
> 长期维护的功能分支需要反复与主线合并/变基时，rerere 能免去重复解决相同冲突的负担。它只在冲突内容完全一致时生效，其余情况仍按常规流程处理。

### 10.8 减少冲突的实践建议

1. **小步提交、频繁同步**：长时间不合并的分支是冲突的温床。
2. **先拉取再开始工作**：动手前把本地分支更新到最新（见 [[#13.4 保持同步的实践原则]]）。
3. **分工清晰**：约定模块的负责边界，减少重叠修改。
4. **统一代码格式**：使用格式化工具与 `.editorconfig`、`.gitattributes`，避免无意义的格式冲突。

### 10.9 动手练习

```bash
echo "main 内容" > clash.txt
git add clash.txt && git commit -m "feat: 添加 clash.txt"
git switch -c side
echo "side 内容" > clash.txt
git add clash.txt && git commit -m "feat: 修改 clash.txt"
git switch main
echo "main 新内容" > clash.txt
git add clash.txt && git commit -m "feat: 再次修改 clash.txt"
git merge side                   # 触发冲突
git status                       # clash.txt 显示为 both modified
# 编辑 clash.txt，保留期望内容并删除冲突标记
git add clash.txt
git commit                       # 完成合并
git log --oneline --graph        # 观察合并提交与两个父提交
```

---

## 11. 变基：线性历史的艺术

`git merge` 与 `git rebase` 都能整合分支，二者的差异不在结果，而在**历史的形态与语义**。

### 11.1 rebase 的原理

变基（rebase）取出当前分支自分叉以来的提交，**按序重新应用到目标分支的最新提交之上**，从而得到没有分叉的直线历史：

```text
变基前（在 feature 上执行 git rebase main）：
        C3 ─ C4   feature
       /
C1 ─ C2 ─ C5      main

变基后：
C1 ─ C2 ─ C5 ─ C3' ─ C4'   feature
```

注意 `C3'`、`C4'` 是**全新的提交**：内容相同，但父提交已变，哈希必然不同。这是理解变基一切约束的关键。

### 11.2 merge 与 rebase 的取舍

| | merge | rebase |
|---|---|---|
| 历史形态 | 保留分叉与合并提交 | 线性、整洁 |
| 是否改写提交 | 否 | 是（重放生成新提交） |
| 历史语义 | 记录"发生过合并"这一事实 | 呈现"开发过程如同一直基于主线"的叙事 |

> [!tip] 实践建议
> - **公共分支（如 main）**：用 merge 保留真实合并记录。
> - **个人功能分支**：合并回主线前先 `git rebase main` 跟上主线，再执行合并，主线历史更清爽。
> - 若拿不准，**优先用 merge**——它更安全，rebase 的收益属于锦上添花。

### 11.3 交互式变基：rebase -i

`git rebase -i` 打开一个待办清单，允许对一段提交进行重排、改写、压缩或删除：

```bash
git rebase -i HEAD~3        # 交互式整理最近 3 个提交
```

编辑器中的清单**最早提交在上**，每条前的关键词决定其命运：

```text
pick  a1b2c3d 提交一
pick  e4f5g6h 提交二
pick  i7j8k9l 提交三

# p, pick    保留（默认）
# r, reword  保留但修改提交信息
# e, edit    暂停以便修改内容
# s, squash  并入上一条提交（合并提交信息）
# f, fixup   并入上一条提交（丢弃本条信息）
# d, drop    删除该提交
```

将后两条改为 `squash` 并保存，即可把三个提交压缩为一个。

### 11.4 fixup 与 autosquash：自动压缩提交

提交后发现需要微调，可先创建"修正提交"，再自动压缩：

```bash
git commit --fixup=<目标提交哈希>     # 创建 fixup! 前缀的修正提交
git commit --squash=<目标提交哈希>    # 创建 squash! 前缀的修正提交
git rebase -i --autosquash <起点>     # 自动把 fixup!/squash! 排到目标之后
```

> [!tip] 一步到位
> `git config --global rebase.autoSquash true` 后，普通的 `git rebase -i` 也会自动执行上述排列。此工作流适合"提交后再打磨"的写作式开发。

### 11.5 rebase 过程中的冲突

变基逐个重放提交，冲突可能在任一提交处出现，处理方式与合并冲突相同，但完成动作不同：

```bash
# 冲突出现 → 编辑文件、删除标记
git add <冲突文件>
git rebase --continue      # 继续重放剩余提交
git rebase --skip          # 跳过当前提交（慎用，会丢弃该提交内容）
git rebase --abort         # 放弃变基，回到变基前状态
```

### 11.6 黄金法则：不重写公共历史

> [!danger] 绝对不要对已推送至公共分支的提交执行 rebase / amend / reset
> 这些操作都会生成新提交替代旧提交。若他人已基于旧提交工作，其本地历史将与你推送的新历史分叉，随后只能靠手工搬运解决，团队协作将陷入混乱。
>
> **安全的边界是：只改写尚未推送、或确定无人基于其工作的提交。**

若确需清理已推送的分支历史（如个人分支被团队确认无人使用），也须使用**带校验的强制推送**：

```bash
git push --force-with-lease    # 仅当远程与你的记录一致时才强制，避免误覆盖他人新提交
```

裸 `git push --force` 应视为禁手（详见 [[#13.2 推送被拒绝时的正确处理]]）。

### 11.7 动手练习

```bash
git switch -c topic
git commit --allow-empty -m "feat: A"
git commit --allow-empty -m "feat: B"
git commit --allow-empty -m "feat: C"
git log --oneline                # 三条提交
git rebase -i HEAD~3             # 将后两条改为 squash，保存退出
git log --oneline                # 观察压缩结果
git switch main
git merge --ff-only topic        # 快进合并，主线保持线性
git branch -d topic
```

---

## 12. 远程仓库与远程跟踪分支

本地仓库只是个人舞台，远程仓库（remote）是团队协作的枢纽。本章先建立概念，同步与推送的具体策略在 [[#13. 推送、拉取与同步策略|第十三章]]。

### 12.1 远程仓库的概念

远程仓库是托管在网络（GitHub、GitLab、Gitee 或自建服务器）上的仓库副本。协作围绕三个动作展开：

- **fetch**：从远程下载新数据（对象与引用）到本地；
- **pull**：下载并整合（fetch + 合并/变基）；
- **push**：把本地提交上传到远程。

分布式架构下，本地与远程互为完整仓库，二者通过**引用同步**保持一致，而非共享同一份文件。

### 12.2 远程的增删改查

```bash
git remote -v                      # 列出远程及其地址（fetch/push 各一条）
git remote add origin <url>        # 添加远程，origin 为惯例名称
git remote show origin             # 查看远程详情（跟踪分支、领先落后）
git remote rename origin upstream  # 重命名
git remote remove origin           # 移除
git remote set-url origin <新url>  # 修改地址（如 HTTPS 与 SSH 互切）
```

### 12.3 远程跟踪分支：origin/main 是什么

执行 fetch 后，远程的每个分支在本地的 `refs/remotes/origin/` 下都有对应的**远程跟踪分支**（如 `origin/main`）。它是**只读的本地指针**，记录"上次同步时远程该分支指向哪里"：

```text
本地 main        → 你的工作分支，可提交、可移动
origin/main      → 上次 fetch 时远程 main 的位置，只能由 fetch/pull 更新
```

> [!important] 这是协作中最易混淆的概念
> `main` 与 `origin/main` 是两个不同的指针：你在 `main` 上提交，`origin/main` 不会移动；只有 `git fetch` 之后 `origin/main` 才反映远程新状态。本地相对远程的领先/落后，就是这两个指针的差距：

```bash
git branch -vv          # 显示各分支与上游的领先（ahead）/ 落后（behind）
git status              # 同样会提示"领先 N 个提交"或"落后 N 个提交"
```

检出远程跟踪分支会进入游离 HEAD 状态，正确做法是基于它创建本地分支：`git switch -c 本地名 origin/远程分支`。以远程跟踪分支为起点创建分支时，Git 会自动建立跟踪关系；本地不存在同名分支而远程存在时，`git switch 分支名` 也会自动基于唯一匹配的远程分支创建并跟踪。

### 12.4 git fetch：下载而不合并

```bash
git fetch                     # 下载全部远程的最新状态，更新远程跟踪分支
git fetch origin              # 指定远程
git fetch origin <分支>       # 只取某分支
git fetch --prune             # 同时清理远程已删除分支的本地引用（见 13.5）
```

> [!tip] fetch 是"观察"，pull 是"行动"
> `git fetch` 只更新 `origin/main` 等远程跟踪分支，**不触碰工作目录与当前分支**，因此绝对安全。推荐流程：先 fetch，用 `git log main..origin/main` 查看远程新增了什么，再决定 `git merge` 还是 `git rebase`。

### 12.5 克隆建立的关联关系

`git clone` 自动完成：创建 `origin` 远程、创建本地 `main` 并检出、将 `main` 的上游设为 `origin/main`。此后在 `main` 上执行 `git push` / `git pull` 时，Git 知道该与 `origin/main` 同步。手动建立这种跟踪关系：

```bash
git push -u origin main                       # 推送并设置上游（-u = --set-upstream）
git branch --set-upstream-to=origin/main      # 为当前分支指定上游
```

### 12.6 认证：SSH 与 HTTPS

推送前必须向远程平台证明身份。两种主流方式：

**SSH（推荐，一次配置长期免密）**

```bash
ssh-keygen -t ed25519 -C "you@example.com"   # 1. 生成密钥对（按提示回车）
cat ~/.ssh/id_ed25519.pub                    # 2. 复制公钥内容
# 3. 平台设置中添加入 SSH Keys（GitHub：Settings → SSH and GPG keys）
ssh -T git@github.com                        # 4. 测试连通性
git remote set-url origin git@github.com:用户名/仓库名.git   # 5. 改用 SSH 地址
```

> [!warning] 私钥安全
> `.pub` 为公钥，可公开；**私钥绝不能外泄**。私钥泄露等同于身份被盗，须立即吊销。

**HTTPS**

使用 `https://github.com/...` 地址，推送时输入用户名与 **Personal Access Token**（GitHub 已不再接受账户密码，Token 在 Settings → Developer settings 中生成）。为避免反复输入，可配置凭据助手：

```bash
git config --global credential.helper cache                  # 内存缓存，默认 15 分钟
git config --global credential.helper 'cache --timeout=3600' # 缓存 1 小时
git config --global credential.helper store                  # 明文存储（不推荐）
```

> [!tip] 更安全的选择
> 优先使用系统级凭据管理器：Windows 的 Git for Windows 自带 Git Credential Manager，macOS 用 Keychain（`credential.helper osxkeychain`），凭据加密存储且与系统账户绑定。

| | SSH | HTTPS |
|---|---|---|
| 首次配置 | 生成密钥并上传公钥 | 生成 Token |
| 日常体验 | 完全免密 | 依赖凭据助手 |
| 防火墙兼容性 | 端口 22/443 | 通常无阻 |
| 适用建议 | 个人主力机器 | 临时环境、受限网络 |

### 12.7 动手练习

```bash
git remote add origin <你的仓库地址>     # 先用任意测试仓库（可在 GitHub 新建空仓库）
git remote -v
git fetch origin                         # 下载远程状态（空仓库则无输出）
git branch -a                            # 观察 origin/main 等远程跟踪分支
git branch -vv                           # 观察 main 的上游与领先/落后关系
```

---

## 13. 推送、拉取与同步策略

### 13.1 git push：推送本地提交

```bash
git push                          # 推送当前分支（已设置上游时）
git push origin main              # 显式指定远程与分支
git push -u origin feature/x      # 首次推送分支并设置上游
git push origin <本地分支>:<远程分支>   # 推送到不同名的远程分支
```

默认行为由 `push.default` 控制，其默认值 `simple` 意味着：`git push` 只推送**当前分支到同名上游**，而非推送全部分支——这一设计避免了误推。

### 13.2 推送被拒绝时的正确处理

```text
! [rejected]        main -> main (non-fast-forward)
hint: Updates were rejected because the tip of your current branch is behind
```

被拒绝的原因是：远程存在你本地没有的提交。此时**绝对不要**强推，标准处置是：

```bash
git pull                 # 1. 拉取并整合远程改动
# 如有冲突：解决 → git add → git commit（或 git rebase --continue）
git push                 # 2. 整合完成后重新推送
```

若本地改动尚未提交，先 `git commit` 或 `git stash` 再 pull。

> [!danger] 关于强制推送
> `git push --force` 会用本地历史**覆盖**远程，远程上他人提交的成果将被抹除，且难以察觉。确需清理已推送历史时（如删除了误传的敏感信息，见 [[#17.2 从历史中彻底移除敏感信息]]），也必须使用 `git push --force-with-lease`——它只在远程状态与你上次获取时一致才允许覆盖，可在一定程度上防止覆盖他人新提交。

### 13.3 git pull 的两种模式

`git pull` = `git fetch` + 整合，整合方式可选：

```bash
git pull                 # 默认：fetch + merge（产生合并提交）
git pull --rebase        # fetch + rebase（保持线性历史）
git pull --ff-only       # 仅允许快进，否则报错（最保守）
```

```bash
# 固定偏好可写入配置
git config --global pull.rebase true     # 所有仓库默认 pull --rebase
git config --global pull.ff only         # 所有仓库默认 pull --ff-only
```

> [!tip] 两种模式的选择
> 个人功能分支跟随主线演进时，`--rebase` 使历史保持线性、清爽；团队主干或对历史形态无要求时，默认 merge 模式更直白。无论哪种，冲突时都可能需要手工解决（merge 模式结束后 `git commit`，rebase 模式用 `git rebase --continue`）。

### 13.4 保持同步的实践原则

1. **开始工作前先同步**：`git pull --ff-only`（或 fetch 后观察），避免基于过时基线开发。
2. **小步快推**：频繁推送小提交，冲突面小、回溯容易。
3. **推送前先拉取**：把"pull → 解决冲突 → push"内化为肌肉记忆。
4. **用 fetch 观察，再决定合并方式**：`git fetch` 后以 `git log HEAD..origin/main` 查看差距。

### 13.5 清理过期的远程分支引用

远程分支删除后，本地对应的远程跟踪分支（如 `origin/feature-x`）不会自动消失：

```bash
git fetch --prune              # 拉取时顺带清理已失效的远程跟踪分支
git remote prune origin        # 单独执行清理
git config --global fetch.prune true   # 让每次 fetch 默认清理
```

> [!note] 遗留引用的危害
> 不清理会导致 `git branch -a` 里堆积大量已不存在的远程分支，造成"这个分支还能用吗"的持续困惑。

### 13.6 删除远程分支与远程标签

```bash
git push origin --delete feature/x    # 删除远程分支
git push origin :feature/x            # 等价的历史写法
git push origin --delete v1.0.0       # 删除远程标签
git tag -d v1.0.0                     # 删除本地标签
```

### 13.7 动手练习

```bash
# 在 GitHub 网页上直接编辑仓库文件并提交（制造远程新提交）
git fetch                              # 先观察：本地工作区不受影响
git log --oneline HEAD..origin/main    # 查看远程新增了哪些提交
git pull --ff-only                     # 快进整合
# 再创建一个本地提交并推送，完成一次完整的同步循环
echo "练习" >> README.md
git commit -am "docs: 同步练习"
git push
```

---

## 14. 协作工作流与 Pull Request

命令是招式，工作流是章法。本章介绍三种常见协作模式与 Pull Request 的实践要点。

### 14.1 集中式工作流

所有成员直接向 `main` 推送，靠频繁 pull 协调。优点是最简单，缺点是缺乏质量关卡、历史杂乱，仅适合单人或极小团队。

### 14.2 GitHub Flow：轻量协作流程

GitHub 官方推荐的协作模型，核心理念只有一条：**main 永远处于可部署状态，任何改动都经由"分支 + Pull Request"合入**。

```mermaid
graph TD
    A[main 主干：始终可发布] --> B[从最新 main 创建功能分支]
    B --> C[小步提交并推送分支]
    C --> D[发起 Pull Request]
    D --> E{代码审查与 CI 检查}
    E -->|通过| F[合并回 main 并部署]
    E -->|需要修改| C
    F --> G[删除已合并的分支]
```

```bash
git switch main && git pull --ff-only      # 1. 从最新主干出发
git switch -c feature/新增功能             # 2. 创建功能分支
# ……开发，小步提交……
git push -u origin feature/新增功能        # 3. 推送分支
# 4. 平台网页上发起 Pull Request → 队友审查、CI 检查
# 5. 全部通过后合并进 main，随后删除远程分支
git switch main && git pull                # 6. 本地同步
git branch -d feature/新增功能             # 7. 清理本地分支
```

> [!tip] PR 的三大价值
> 1. **质量关卡**：合并前必经代码审查（Code Review）；
> 2. **知识共享**：审查过程让团队了解彼此的改动；
> 3. **可追溯**：讨论记录解释了"为什么这么改"，未来读历史时不再靠猜。

### 14.3 Git Flow 与主干开发简介

**Git Flow**（Vincent Driessen 提出）为有固定发布周期的项目设计，维护 `main`（正式发布）与 `develop`（开发基线）两条长期分支，以及三类短期分支：

```text
main ────────────────────────────► 只接受来自 release 与 hotfix 的合并
  └── develop ───────────────────► 日常集成基线
        ├── feature/*  ──► 功能分支，完成后并入 develop
        └── release/*  ──► 发布分支，冻结后并入 main 与 develop
hotfix/* ──► 基于 main 的紧急修复，完成后并入 main 与 develop
```

配套的 `git-flow` 扩展命令可自动化上述流程，但模型本身用普通 Git 命令同样可以实现。其缺点是分支多、流程重，对持续部署不友好。

**主干开发（Trunk-based Development）** 则是另一个极端：所有人频繁、小步地直接合入主干，依赖特性开关（feature flag）与完善的自动化测试保障质量。现代互联网团队多采用"GitHub Flow 或主干开发 + 短分支"的组合。

| | GitHub Flow | Git Flow | 主干开发 |
|---|---|---|---|
| 长期分支 | 仅 main | main + develop | 仅 main |
| 分支存活期 | 数小时至数天 | 数天至数周 | 极短 |
| 适合 | 持续部署的多数团队 | 多版本并行维护的产品 | 发布节奏极快的团队 |

### 14.4 Pull Request 的最佳实践

- **保持小而聚焦**：单一 PR 只解决一个问题，审查快、冲突少；
- **标题与描述清晰**：说明改了什么、为什么、如何验证；关联对应 issue；
- **尽早发起**：用 Draft PR 在开发中途即可发起，边写边收集反馈；
- **审查前自查**：确认无调试代码、无敏感信息、通过本地测试；
- **认真对待审查意见**：逐条回复或修改，PR 是双向学习的机会。

### 14.5 平台侧的三种合并方式

平台在 PR 合并时提供三种按钮，对应不同历史形态：

| 方式 | 效果 | 特点 |
|------|------|------|
| Create a merge commit | 传统合并提交，保留全部历史 | 历史最完整 |
| Squash and merge | 全部提交压缩为一个并入主线 | 主线干净，丢失分提交粒度 |
| Rebase and merge | 将分支提交逐个重放到主线顶端 | 线性且保留分提交 |

> [!tip] 团队应统一约定
> 三种方式各有利弊，关键是**全团队一致**。追求主线整洁的团队常选 Squash and merge；重视提交粒度的团队选 Rebase and merge。

### 14.6 工作流选择的建议

- 个人项目：直接 main + 少量分支即可，重在养成规范提交的习惯；
- 中小团队持续部署：**GitHub Flow**，简单可靠；
- 多版本发布、节奏固定的产品：**Git Flow**；
- 大型快速迭代团队：**主干开发 + 短分支 + 特性开关**。

---

## 第三篇 · 进阶篇：原理与专业工具

## 15. 集成工具箱：cherry-pick、stash、tag、bisect 与 worktree

本章收录五个高频进阶命令，它们解决的是日常协作中反复出现的中等难度问题。

### 15.1 cherry-pick：精选提交

`cherry-pick` 把**指定的提交**（而非整条分支）复制到当前分支。典型场景：线上修复提交在 `develop` 上，需要单独把它带入 `main`：

```bash
git log --oneline develop           # 1. 找到目标提交哈希
git cherry-pick <hash>              # 2. 复制到当前分支（生成新哈希的提交）
git cherry-pick <h1> <h2> <h3>      # 一次挑选多个
git cherry-pick develop~2..develop  # 挑选一段连续提交（不含 develop~2）
```

冲突时按合并冲突的流程处理，完成后 `git cherry-pick --continue`；放弃则 `git cherry-pick --abort`。

> [!warning] 复制而非移动
> 被挑选的提交在两条分支上各有一份（哈希不同）。日后两分支再合并时可能出现内容重复或冲突，须人工判断取舍。

### 15.2 stash：临时保存未完成的工作

开发途中需要切换分支处理紧急任务，而手头改动尚未成形到可提交，此时用 `git stash` 把改动临时收起来：

```bash
git stash                 # 保存改动（已跟踪文件），工作目录恢复干净
git stash -u              # 连同未跟踪的新文件一起保存
git stash list            # 列出所有储藏
git stash pop             # 恢复最近一次储藏并删除该条记录
git stash apply           # 恢复但不删除（可用于恢复到多个分支）
git stash drop            # 删除某条储藏
git stash clear           # 清空全部储藏
git stash show -p         # 查看最近一次储藏的差异内容
```

典型流程：

```bash
# feature 分支改到一半，收到紧急修复任务
git stash                 # 1. 收好手头工作
git switch main           # 2. 干净地切走
git switch -c hotfix      # 3. 修复并提交
git switch feature        # 4. 返回原分支
git stash pop             # 5. 恢复刚才的工作
```

> [!warning] pop 也可能产生冲突
> 若储藏前后同一文件都有新改动，`pop` 会按合并冲突处理：解决后 `git add` 并完成提交即可。为避免丢失，冲突时可先用 `git stash apply` 保留储藏原件，确认无误再 `drop`。
>
> 若储藏后误删了分支，`git stash branch <新分支名>` 可从储藏创建分支，完整找回工作现场。

### 15.3 tag：为历史打上锚点

标签是给特定提交附加的**固定名字**，主要用于标记版本发布点：

```bash
git tag                          # 列出全部标签
git tag v1.0.0                   # 轻量标签：仅一个指针
git tag -a v1.0.0 -m "1.0 正式版"  # 附注标签：含作者、日期、说明（正式发布推荐）
git tag -a v1.0.0 <hash> -m "补打" # 为历史中的某提交打标签
git show v1.0.0                  # 查看标签详情
```

```bash
git push origin v1.0.0           # 推送单个标签（默认 push 不含标签）
git push origin --tags           # 推送全部标签
git tag -d v1.0.0                # 删除本地标签
git push origin --delete v1.0.0  # 删除远程标签
```

> [!note] 检出标签与游离 HEAD
> `git checkout v1.0.0` 进入游离 HEAD 状态（见 [[#9.4 游离 HEAD 状态]]）。若要基于某版本继续开发，应 `git switch -c 新分支 v1.0.0`。版本号建议遵循**语义化版本（SemVer）**：`主版本.次版本.修订号`，便于工具与团队理解兼容性约定。

### 15.4 bisect：二分定位问题提交

"上周还好好的，现在坏了"——`git bisect` 用二分法在对数时间内定位引入缺陷的提交：

```bash
git bisect start
git bisect bad                    # 标记当前（坏的）提交
git bisect good v1.0.0            # 标记一个已知正常的提交
# Git 自动检出区间中点的提交，测试后给出判断：
git bisect good                   # 该版本正常 → 继续右半区
git bisect bad                    # 该版本有问题 → 继续左半区
# 反复几次后 Git 指出："第一个有问题的提交是 xxxx"
git bisect reset                  # 退出二分模式，回到原分支
```

> [!tip] 自动化二分
> 若问题可被脚本判定，`git bisect run <测试命令>` 会自动执行全过程：命令退出码 0 视为正常，非 0 视为异常。配合 CI 的测试用例，可以无人值守地定位回归。

### 15.5 worktree：同时维护多个工作目录

一个仓库默认只有一个工作目录。`git worktree` 允许**同一个仓库同时挂载多个工作目录**，各自检出不同分支：

```bash
git worktree add ../hotfix -b hotfix   # 在相邻目录检出新分支 hotfix
git worktree add ../v1.0 v1.0.0        # 检出某个标签（只读浏览）
git worktree list                      # 列出全部工作目录
git worktree remove ../hotfix          # 移除（工作目录须干净）
```

> [!tip] 典型场景
> - 无需 stash 即可"并行"处理紧急任务：主工作目录留在功能分支，另一工作目录修 hotfix；
> - 同时构建或运行两个版本进行对比；
> - 克隆大仓库后想在不同分支间快速切换而不重建文件。

> [!warning] 一条限制
> **同一分支不能同时被两个工作目录检出**（会破坏"工作目录=分支状态"的假设）。需要时用 `-b` 创建新分支。

### 15.6 动手练习

```bash
# stash 与 cherry-pick 组合练习
echo "半成品" > wip.txt
git stash -u                       # 连未跟踪文件一起储藏
git switch main
git switch -c hotfix
echo "修复" >> README.md
git commit -am "fix: 紧急修复"
git log --oneline -1               # 记下该提交哈希
git switch main
git cherry-pick <修复提交哈希>      # 把修复也带入 main
git switch -c back && git stash pop   # 恢复半成品
git tag -a v0.1 -m "练习标签"
git tag
```

---

## 16. Git 内部原理：对象模型与引用

理解底层模型后，前文所有命令将从"记忆的咒语"变为"自然的推论"。本章参照 Pro Git"Git 内部原理"部分的主题组织，内容为自行整理。

### 16.1 内容寻址的对象数据库

Git 是一个**内容寻址（content-addressable）文件系统**：任何数据存入时，都按其内容计算出哈希值作为键名（当前主流为 SHA-1，Git 自 2.29 起支持向 SHA-256 的实验性迁移）。推论：

- 内容相同 → 哈希相同 → 自动去重，重复数据只存一份；
- 内容被篡改 → 哈希不符 → 可被立即检测（见 [[#17.3 校验仓库完整性：git fsck]]）；
- 所有"对象"不可变，修改必然产生新对象——这正是历史可追溯、可校验的根基。

### 16.2 四类对象：blob、tree、commit、tag

对象数据库只有四类对象：

| 对象 | 存储内容 | 对应概念 |
|------|---------|---------|
| **blob** | 某个文件的内容（不含文件名） | 文件快照 |
| **tree** | 目录结构：文件名/目录名 → blob/tree 的映射 | 目录快照 |
| **commit** | 指向一棵 tree、父提交、作者/提交者与信息 | 一次提交 |
| **tag** | 指向一个提交 + 标签信息（附注标签） | 发布锚点 |

一次提交的结构：

```text
commit 对象
  ├── tree：项目根目录的快照
  │     ├── blob：README.md 的内容
  │     └── tree：src/ 子目录
  │           └── blob：main.py 的内容
  ├── parent：父提交（首次提交无此项；合并提交有两个）
  ├── author / committer：作者与提交者（时间、姓名、邮箱）
  └── message：提交说明
```

### 16.3 引用与 HEAD

对象靠哈希寻址，但哈希不便于人记忆，于是引入**引用（ref）**——保存在 `.git/refs/` 下、内容为一个哈希的指针文件：

| 引用目录 | 含义 |
|---------|------|
| `refs/heads/*` | 本地分支 |
| `refs/tags/*` | 标签 |
| `refs/remotes/<remote>/*` | 远程跟踪分支 |

`HEAD` 通常是**符号引用**，内容为"指向哪个分支"而非哈希：

```bash
cat .git/HEAD            # 输出：ref: refs/heads/main
git rev-parse HEAD       # 解引用，得到 HEAD 当前指向的提交哈希
```

分支因此只是"一个有名字的引用"——[[#9.1 分支的本质：一个可移动的指针]] 在此得到机制层面的解释。

### 16.4 松散对象与打包文件

对象最初以**松散对象（loose object）**形式存放：`.git/objects/哈希前两位/哈希其余部分`，每个对象一个文件。数量过多时，Git 自动将其打包进**包文件（packfile）**：`.git/objects/pack/*.pack` 中按差异压缩存储，并用索引文件记录映射。日常无需关心，只在了解 `git gc` 的行为时有意义（见 [[#18.6 仓库维护：gc 与 maintenance]]）。

### 16.5 上层命令与底层命令

Git 的命令分为两类：

- **上层命令（porcelain）**：面向用户、输出友好，如 `git log`、`git status`、`git add`；
- **底层命令（plumbing）**：面向脚本、输出稳定，如 `git rev-parse`、`git cat-file`、`git hash-object`。

日常使用上层命令即可；底层命令是观察与调试原理的窗口。

### 16.6 手动探索练习

```bash
echo "hello" > a.txt
git add a.txt
git commit -m "feat: a.txt"

git rev-parse HEAD                  # 当前提交的哈希
git cat-file -p HEAD                # 查看该提交对象：可见 tree、parent、作者、信息
git ls-tree HEAD                    # 列出根 tree 的内容：可见 a.txt 对应的 blob
git cat-file -p HEAD:a.txt          # 用 <提交>:<路径> 直接读取文件内容
git hash-object -w a.txt            # 手工写入 blob，返回哈希
git cat-file -t <哈希>               # 查看某对象的类型
git fsck                            # 校验对象库完整性
```

> [!tip] 阅读建议
> 若想进一步深入（如索引文件格式、传输协议），推荐精读 Pro Git 的"Git 内部原理"一章，本笔记的资源清单见 [[#20.2 推荐学习资源]]。

---

## 17. 数据安全与历史重写

### 17.1 历史重写的代价

`rebase -i`、`amend`、`reset` 等命令的共同点是**用新提交替代旧提交**。对私有、未推送的历史这毫无问题；一旦历史已经共享，重写意味着：

- 他人基于旧提交的工作全部"悬空"，必须手工搬运；
- 同一改动以不同哈希存在两份，历史图上出现重复提交；
- 团队信任受损：不确定哪个版本才是"真相"。

因此重写公共历史的前提只有一个：**所有协作者明确知情并同意迁移**。

### 17.2 从历史中彻底移除敏感信息

若密码、密钥或内部数据已被提交（即使后来删除），历史中仍保留着内容，必须重写历史才能清除。标准流程：

```bash
# 第一步：立即吊销/重置该凭据！
# 改写历史只能让内容不再出现在仓库中，无法保证它未被他人拉取过。

# 第二步：重写历史。现代推荐 git-filter-repo（官方推荐，需安装）：
pip install git-filter-repo
git filter-repo --invert-paths --path secret.txt    # 从全部历史中删除该文件
git filter-repo --invert-paths --path-glob '*.pem'  # 或按通配符批量删除

# 备选工具：
#   BFG Repo-Cleaner：处理超大仓库更快（rtyley/bfg-repo-cleaner）
#   git filter-branch：内置旧方案，速度慢，官方已不推荐

# 第三步：强制推送并通知协作者
git push --force-with-lease --all
git push --force-with-lease --tags
# 所有协作者须重新克隆，不要继续使用旧副本
```

> [!danger] 源头预防胜于事后补救
> 从一开始就把 `.env`、`*.key`、`*.pem` 等写入 [[#6.1 .gitignore 的规则语法|.gitignore]]，并养成"提交前 `git status` + `git diff --cached` 复查"的习惯。事后清除的成本远高于事前预防。

### 17.3 校验仓库完整性：git fsck

```bash
git fsck                      # 检查对象库的连通性与完整性
git fsck --full               # 更彻底的检查（较大仓库较慢）
```

Git 以哈希链保证完整性：任何对象损坏都会导致校验失败。若本地仓库损坏，最稳妥的恢复方式是从完好的远端重新克隆；若损坏发生在服务端，则需从其他克隆恢复。

### 17.4 数据安全原则小结

> [!important] 四句总纲
> 1. **已提交的内容极难丢失**——绝大多数操作只增不删；
> 2. **未提交的内容没有任何保护**——丢弃前务必确认；
> 3. **已推送的历史原则上不改写**——撤销用 revert，清理靠团队约定；
> 4. **密钥泄露时先吊销，再清史**——顺序不可颠倒。

---

## 18. 钩子、签名与仓库维护

### 18.1 Git 钩子：事件驱动的自动化

钩子（hooks）是 Git 在特定事件发生时自动执行的脚本，位于每个仓库的 `.git/hooks/` 目录（内置样本以 `.sample` 结尾，去掉后缀即启用）：

| 钩子 | 触发时机 | 典型用途 |
|------|---------|---------|
| `pre-commit` | 提交前 | 代码格式检查、静态分析、阻止调试代码 |
| `prepare-commit-msg` | 提交信息编辑前 | 自动注入模板（如关联工单号） |
| `commit-msg` | 提交信息生成后 | 校验提交信息是否符合规范 |
| `post-commit` | 提交完成后 | 通知、更新文档 |
| `pre-rebase` | 变基前 | 阻止对受保护分支变基 |
| `post-checkout` / `post-merge` | 切换/合并后 | 同步依赖、重建生成物 |
| `pre-push` | 推送前 | 跑完整测试，拦截坏代码 |

服务端还有 `pre-receive`、`update`、`post-receive` 等钩子，用于在中心服务器上强制执行团队策略。

```bash
# 示例：commit-msg 钩子校验约定式提交格式
cat > .git/hooks/commit-msg <<'EOF'
#!/bin/sh
if ! grep -qE '^(feat|fix|docs|style|refactor|test|chore)(\(.+\))?:' "$1"; then
  echo "提交信息须符合 Conventional Commits 格式" >&2
  exit 1
fi
EOF
chmod +x .git/hooks/commit-msg      # Unix 需赋予执行权限
```

> [!warning] 钩子默认不入库
> `.git/hooks/` 不被版本控制跟踪，无法随仓库分发给团队。共享方案有二：把钩子脚本放进被跟踪的目录，并用 `git config core.hooksPath <目录>` 指向它；或借助 husky（Node.js 生态）等框架统一管理。个人使用则放在本地即可。

### 18.2 提交签名：GPG 与 SSH

签名使他人可以验证"该提交确由你完成、内容未被篡改"。两种方式：

**GPG（传统）**

```bash
gpg --full-generate-key                    # 1. 生成 GPG 密钥对
gpg --armor --export <你的邮箱>            # 2. 复制公钥，添加到 GitHub Settings → SSH and GPG keys
git config --global user.signingkey <密钥ID>   # 3. 配置签名密钥
git commit -S -m "签名提交"                # 4. 用 -S 提交
git config --global commit.gpgsign true   # 之后默认全部签名
git log --show-signature                   # 验证提交签名
```

**SSH 签名（GitHub 现行推荐）**：复用已有的 SSH 密钥，无需额外软件：

```bash
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub   # 注意是公钥
git commit -S -m "SSH 签名提交"
```

> [!note] 何时需要
> 个人项目非必需；开源项目、发布流程与安全敏感团队普遍要求。掌握 `-S` 提交与 `--show-signature` 验证即可按需启用。

### 18.3 子模块：管理嵌套仓库

当项目需要引用另一个 Git 仓库的**特定版本**，又不希望把其代码复制进来时，使用子模块（submodule）：

```bash
git submodule add <url> <目录>      # 添加子模块（生成 .gitmodules 配置）
git submodule update --init --recursive   # 克隆后初始化全部子模块
git submodule update --remote       # 将子模块更新到其远程最新提交
git submodule foreach git pull      # 对所有子模块批量执行命令
```

```bash
git clone --recurse-submodules <url>   # 克隆时一步到位初始化子模块
```

> [!warning] 子模块的两个特性
> 1. 父仓库记录的是子模块**精确的提交哈希**（"锁定版本"），子模块自身的新提交不会自动同步给父仓库；
> 2. 克隆父仓库后子模块目录默认为空，**必须**执行 `git submodule update --init`。
> 二者常造成"为什么我克隆下来是空目录"的困惑。若依赖关系可以用包管理器（npm、pip 等）表达，通常优于子模块。

### 18.4 Git LFS：大文件支持

普通 Git 会把大文件（音视频、二进制资源、模型权重）的每个版本都完整存入历史，仓库迅速膨胀。**Git LFS**（Large File Storage）把大文件内容存放在远端专用存储，仓库中只保留轻量指针文件：

```bash
git lfs install                       # 一次性初始化
git lfs track "*.psd" "*.mp4" "*.zip" # 声明哪些文件交由 LFS 管理
git add .gitattributes && git commit -m "chore: 启用 LFS"
# 之后按常规流程 add / commit / push，LFS 自动接管
```

> [!note] 前提与限制
> 需要远程平台支持（GitHub/GitLab 等），免费配额有限（GitHub 免费套餐约为 1GB 存储与每月 1GB 带宽），超出需付费；克隆方也需安装 LFS 客户端。跟踪规则写入 `.gitattributes`，见 [[#6.3 .gitattributes：按路径定制行为]]。

### 18.5 其他实用工具：archive、bundle 与 notes

```bash
# archive：导出不含 .git 历史的源码快照
git archive --format=zip -o 项目_1.0.zip v1.0.0
git archive --format=tar HEAD | tar -x -C 目标目录

# bundle：把仓库打包成单个文件，离线转移
git bundle create repo.bundle --all
git clone repo.bundle 新目录          # 从 bundle 克隆

# notes：为提交附加说明，不改写历史
git notes add -m "已通过安全评审" <hash>
git log --notes                      # 展示附注
```

> [!tip] 场景
> `archive` 适合交付"干净源码包"或部署；`bundle` 适合无网络环境（如内网）间的仓库迁移；`notes` 适合在不重写历史的前提下补充评审结论等信息。

### 18.6 仓库维护：gc 与 maintenance

```bash
git gc                      # 打包对象、清理不可达数据（Git 多数情况下自动执行）
git gc --prune=now          # 立即清理不可达对象
git maintenance run         # Git 2.30+：按计划执行一揽子维护任务
```

> [!tip] 一般无需手动干预
> 日常使用中 Git 会在适当操作后自动触发垃圾回收。仅当仓库异常膨胀（如刚完成大量 rebase / filter-repo 操作）时才需要手动 `git gc --prune=now`。注意：过早清理会缩短 [[#8.7 git reflog：最后的安全网|reflog]] 的保护窗口。

---

## 附录

## 19. 常见问题排查

### 19.1 排查问题的通用思路

1. **先看状态**：`git status` 确认当前处于哪个区域、哪种操作中途；
2. **再看历史**：`git log --oneline` 与 `git reflog` 确认历史与本地操作轨迹；
3. **读懂报错**：Git 的错误信息通常自带提示（hint），多数问题按提示即可解决；
4. **对照本表**：按下述分类查找对应条目，或查阅 [[Git/Git 速查表|速查表]] 的紧急自救区。

### 19.2 错误速查：配置与提交类

| 现象 | 原因 | 解决 |
|------|------|------|
| `Please tell me who you are` | 未配置提交身份 | `git config --global user.name/email`（见 [[#3.3 必要配置项]]） |
| `fatal: not a git repository` | 当前目录不在仓库内 | `cd` 到仓库目录，或 `git init` / `git clone` |
| `error: pathspec ... did not match any file` | 拼错路径，或文件尚未被跟踪 | 检查文件名；未跟踪文件须先 `git add` |
| 中文文件名显示为转义码 | 默认转义输出 | `git config --global core.quotepath false` |
| 提交后发现信息错误/漏文件 | 疏忽 | `git commit --amend`（见 [[#8.4 git commit --amend：修正上一次提交]]） |

### 19.3 错误速查：分支、合并与远程类

| 现象 | 原因 | 解决 |
|------|------|------|
| `CONFLICT ... Automatic merge failed` | 同处修改，无法自动合并 | 按流程解决冲突（见 [[#10.5 解决冲突的标准流程]]） |
| `fatal: You have not concluded your merge (MERGE_HEAD exists)` | 上次合并未完成 | `git merge --abort` 放弃，或完成冲突解决后提交（见 [[#10.6 中止合并：安全退出]]） |
| `error: Your local changes ... would be overwritten by checkout` | 未提交改动与切换目标冲突 | 先 `git commit` 或 `git stash`（见 [[#15.2 stash：临时保存未完成的工作]]） |
| `! [rejected] (non-fast-forward)` | 远程有本地缺失的提交 | `git pull` → 解决冲突 → `git push`（见 [[#13.2 推送被拒绝时的正确处理]]） |
| `fatal: refusing to merge unrelated histories` | 两仓库无共同祖先（如合并两个独立 init 的仓库） | 确认后加 `--allow-unrelated-histories` |
| `HEAD detached at ...` | 检出了标签/提交/远程跟踪分支 | 见 [[#9.4 游离 HEAD 状态]] |

### 19.4 错误速查：认证与平台类

| 现象 | 原因 | 解决 |
|------|------|------|
| `Permission denied (publickey)` | SSH 公钥未配置/未加载 | 检查公钥已添加平台；`ssh -T git@github.com` 验证（见 [[#12.6 认证：SSH 与 HTTPS]]） |
| `SSL certificate problem` | HTTPS 证书不受信任（自签名/代理） | 修复证书链；或临时 `git config http.sslVerify false`（不推荐） |
| 每次 push 都要输入密码 | HTTPS 未配置凭据助手 | 配置 credential helper 或改用 SSH（见 [[#12.6 认证：SSH 与 HTTPS]]） |
| 推送超过 100MB 的文件被拒 | 平台单文件大小限制 | 改用 Git LFS（见 [[#18.4 Git LFS：大文件支持]]） |
| `Filename too long`（Windows） | 系统路径长度限制 | `git config --global core.longpaths true` |
| `warning: LF will be replaced by CRLF` | 跨平台换行符转换提示 | 见 [[#19.5 重点场景详解]] |

### 19.5 重点场景详解

**场景一：推送被拒后误用强推怎么办。** 立即用 `git reflog` 与远程协作确认受影响范围：若远程已有他人新提交被覆盖，可在本地的 reflog 中找到覆盖前状态，重新 `git push --force-with-lease` 恢复，并第一时间通知团队。预防手段是永远不裸用 `--force`。

**场景二：仓库里已跟踪了本应忽略的文件。** `.gitignore` 对已跟踪文件无效。处置：`git rm --cached <file>` 移出版本控制（磁盘保留），随后写入 `.gitignore` 并提交；若内容敏感，再按 [[#17.2 从历史中彻底移除敏感信息]] 清理历史。

**场景三：CRLF 警告与换行符治理。** Windows 检出为 CRLF、仓库内为 LF 是推荐策略。团队级方案：在 `.gitattributes` 中声明 `*.sh text eol=lf`、`*.md text` 等规则（见 [[#6.3 .gitattributes：按路径定制行为]]），并提交入库；`core.autocrlf` 仅作个人兜底。

**场景四：误提交敏感信息。** 严格执行三步骤：立即吊销凭据 → 用 git-filter-repo/BFG 重写历史 → `git push --force-with-lease` 并通知所有人重新克隆（完整流程见 [[#17.2 从历史中彻底移除敏感信息]]）。

---

## 20. 图形工具与推荐学习资源

### 20.1 图形化工具

- **gitk / git gui**：随 Git 自带的历史浏览器与基础界面，`gitk --all` 查看全部分支；
- **IDE 集成**：VS Code、JetBrains 系列内置差异查看、冲突解决与分支面板，是日常最顺手的辅助；
- **第三方客户端**：GitKraken、SourceTree、Fork 等，提供可视化历史与操作界面。

> [!note] 工具与命令行不矛盾
> 命令行是理解 Git 的必经之路——本笔记所有练习均基于命令行；图形工具则用于提速差异阅读与冲突解决。建议的顺序是：**先用命令行建立理解，再用图形工具提升效率**。

### 20.2 推荐学习资源

| 资源 | 说明 |
|------|------|
| **Pro Git**（git-scm.com/book，含官方中文版） | 权威参考书，本笔记知识体系的主要参照 |
| **Atlassian Git 教程**（atlassian.com/git） | 分支模型与工作流的系统讲解 |
| **GitHub 官方文档**（docs.github.com） | 平台操作、PR、认证与安全实践 |
| **Learn Git Branching**（learngitbranching.js.org） | 交互式闯关练习分支与变基，强烈推荐 |
| **Oh Shit, Git!?!**（ohshitgit.com） | 常见翻车场景的急救手册 |
| **git 官方手册**（git-scm.com/doc） | 命令参考与全部配置项 |

### 20.3 结语与下一步

至此，本笔记覆盖了从三区模型到内部原理的完整主线。Git 的学习曲线符合"先难后易"：一旦心智模型建立，其余命令皆为水到渠成。最后的建议：

1. **让 `git status` 成为本能**——不确定时先看状态；
2. **坚持小步、规范的提交**——历史质量决定协作效率；
3. **遇到问题先查速查表** [[Git/Git 速查表]]，再回本笔记深读；
4. **在真实项目中成长**——学习 Git 的最好方式，永远是实际用它。

> [!quote] 关于学习心态
> Git 不是靠"背命令"学会的，而是靠"理解模型 + 反复实践"。哪怕只记住三区模型、分支指针与"已推送不改写"三条，也足以应对日常开发中的绝大多数场景。
