---
title: Git 速查表
date: 2026-08-20
tags:
  - git
  - 速查表
aliases:
  - Git Cheat Sheet
  - Git 命令速查
  - Git命令速查表
cssclasses:
  - wide
---

# Git 速查表

> 遇到问题快速定位用这张表。每条命令都链接到 [[Git/Git 学习笔记]] 的对应章节，想深入理解就点进去。
>
> **万能第一步：先执行 `git status`**，它会告诉你现在处于什么状态、下一步该做什么。

---

## 紧急自救（出问题先看这里）

| 问题 | 解决命令 | 深入阅读 |
|------|---------|---------|
| 改乱了未提交的文件，想恢复 | `git restore <file>` | [[Git/Git 学习笔记#8.2 git restore：撤销工作目录与暂存区\|git restore]] |
| add 错了文件，想取消暂存 | `git restore --staged <file>` | [[Git/Git 学习笔记#8.2 git restore：撤销工作目录与暂存区\|取消暂存]] |
| 提交信息写错了 | `git commit --amend -m "新信息"` | [[Git/Git 学习笔记#8.4 git commit --amend：修正上一次提交\|amend]] |
| 提交后后悔，想撤销 | `git reset --soft HEAD~1`（保留改动）/ `git reset --hard HEAD~1`（丢弃） | [[Git/Git 学习笔记#8.3 git reset：三种模式详解\|reset 三模式]] |
| 提交"丢了"，找不回来 | `git reflog` → `git reset --hard <hash>` | [[Git/Git 学习笔记#8.7 git reflog：最后的安全网\|reflog]] |
| 撤销已推送到远程的提交 | `git revert <hash>`（生成反向提交，不改历史） | [[Git/Git 学习笔记#8.5 git revert：安全地撤销已发布提交\|revert]] |
| push 被拒绝（远程有新提交） | `git pull` → 解决冲突 → `git push` | [[Git/Git 学习笔记#13.2 推送被拒绝时的正确处理\|push 被拒]] |
| 改到一半要切换分支 | `git stash` → 切走 → 回来 `git stash pop` | [[Git/Git 学习笔记#15.2 stash：临时保存未完成的工作\|stash]] |
| 合并冲突不知道怎么解决 | `git status` 找冲突文件 → 编辑 → `git add` → `git commit` | [[Git/Git 学习笔记#10.5 解决冲突的标准流程\|解决冲突]] |
| 冲突太乱想放弃 | `git merge --abort` / `git rebase --abort` / `git cherry-pick --abort` | [[Git/Git 学习笔记#10.6 中止合并：安全退出\|中止操作]] |
| 提示"合并未完成"无法继续操作 | `git merge --abort` 或完成冲突提交 | [[Git/Git 学习笔记#19.3 错误速查：分支、合并与远程类\|错误排查]] |
| 检出标签/旧提交后处于游离状态 | `git switch -c 新分支` 或 `git switch main` | [[Git/Git 学习笔记#9.4 游离 HEAD 状态\|游离 HEAD]] |
| 误提交了密码/密钥 | 先吊销 → filter-repo/BFG 重写历史 → `--force-with-lease` 强推 | [[Git/Git 学习笔记#17.2 从历史中彻底移除敏感信息\|敏感信息处理]] |

---

## 快速上手：最小命令集

```bash
git init                        # 当前目录建立仓库
git add .                       # 暂存全部改动
git commit -m "feat: 初始化项目" # 提交
git status                      # 查看状态
git log --oneline               # 查看历史
```

→ [[Git/Git 学习笔记#4. 获取仓库：git init 与 git clone|获取仓库]] · [[Git/Git 学习笔记#5. 记录变更：add 与 commit|记录变更]] · [[Git/Git 学习笔记#使用指南与学习路径|学习路径]]

---

## 配置

```bash
git config --global user.name "名字"
git config --global user.email "邮箱"
git config --global core.editor "code --wait"
git config --global init.defaultBranch main
git config --global core.quotepath false      # 中文文件名正常显示
git config --global core.autocrlf true        # Windows 换行符转换
git config --global alias.lg "log --oneline --graph --all"
git config --list / --show-origin user.name   # 查看配置及其来源
git help <命令>                                # 打开手册页
```

→ [[Git/Git 学习笔记#3. 安装、配置与获取帮助|配置详解]]

---

## 仓库与远程

```bash
git init                         # 本地初始化
git clone <url>                  # 克隆完整仓库
git clone --depth 1 <url>        # 浅克隆（仅最近一次提交）
git remote -v                    # 查看远程
git remote add origin <url>      # 添加远程
git remote set-url origin <url>  # 修改地址（HTTPS ↔ SSH）
git remote show origin           # 远程详情
git fetch                        # 下载远程状态（不动工作区）
git fetch --prune                # 同步清理已失效的远程引用
```

→ [[Git/Git 学习笔记#4. 获取仓库：git init 与 git clone|init/clone]] · [[Git/Git 学习笔记#12.2 远程的增删改查|远程管理]] · [[Git/Git 学习笔记#12.4 git fetch：下载而不合并|fetch]]

---

## 日常循环：状态 → 暂存 → 提交 → 推送

```bash
git status                        # 先看状态（最重要）
git add <file>                    # 暂存指定文件
git add .                         # 暂存当前目录新增与修改
git add -A                        # 暂存全仓库的新增、修改与删除
git add -u                        # 仅暂存已跟踪文件的改动
git add -p <file>                 # 按行块挑选暂存
git commit -m "feat: ..."         # 提交
git commit -am "fix: ..."         # 已跟踪文件：暂存修改+提交一步完成
git mv <旧名> <新名>              # 重命名并暂存
git rm <file> / git rm --cached <file>   # 删除并暂存 / 仅停止跟踪
git push                          # 推送（已设置上游时）
git pull / git pull --rebase      # 拉取并整合（合并 / 变基两种模式）
```

> [!warning] 有未跟踪新文件时别用 `-am`
> `git commit -am` 只处理已跟踪文件，新文件必须**先 `git add`**。

→ [[Git/Git 学习笔记#5.2 git add 的三个变体：. 、-A 与 -u|add 三变体]] · [[Git/Git 学习笔记#5.3 精确暂存：git add -p\|add -p]] · [[Git/Git 学习笔记#13.3 git pull 的两种模式|pull 两种模式]]

---

## 忽略与属性文件

```bash
printf "node_modules/\n*.log\n.env\n" > .gitignore   # 创建忽略规则
git check-ignore -v <file>           # 查某文件被哪条规则忽略
git status --ignored                 # 列出所有被忽略文件
git add -f <file>                    # 强制添加被忽略文件（慎用）
git rm --cached <file>               # 停止跟踪但保留磁盘文件
```

`.gitattributes` 按路径定制行为：`*.sh text eol=lf`、`*.png binary`、`*.psd filter=lfs diff=lfs merge=lfs -text`

→ [[Git/Git 学习笔记#6.1 .gitignore 的规则语法|.gitignore 语法]] · [[Git/Git 学习笔记#6.3 .gitattributes：按路径定制行为|.gitattributes]]

---

## 查看与检索

```bash
git status -s                      # 简短状态
git log --oneline --graph --all    # 全分支图形历史
git log --oneline -- <file>        # 只看某文件的历史
git log --follow -- <file>         # 跨重命名追溯
git log -S "关键词"                 # 定位某字符串被增删的提交
git log --author="名字" --since="2 weeks ago"   # 过滤作者与时间
git log --grep="登录" --merges      # 按提交信息 / 合并提交过滤
git show <hash>                    # 某提交详情与差异
git shortlog -sn                   # 按作者统计提交数
git describe --tags                # 生成版本描述（v1.0.0-4-g9ab3cde）
git diff                           # 工作目录 vs 暂存区
git diff --cached                  # 暂存区 vs 上次提交
git diff HEAD                      # 工作目录 vs 上次提交
git diff --stat / --word-diff      # 统计摘要 / 单词粒度差异
git blame <file>                   # 每行是谁、哪次提交改的
git grep "文本" v1.0.0             # 在工作区或历史版本中搜索
```

→ [[Git/Git 学习笔记#7. 查看历史与比较差异：status、log 与 diff|查看与比较全章]]

---

## 撤销与修正（按文件所在区域选命令）

| 区域 | 命令 | 效果 |
|------|------|------|
| 工作目录 | `git restore <file>` | 丢弃未暂存改动（不可恢复） |
| 暂存区 | `git restore --staged <file>` | 取消暂存，改动保留 |
| 任意 | `git restore --source=<commit> <file>` | 从指定提交恢复该文件 |
| 提交 | `git reset --soft HEAD~1` | 撤销提交，改动留在暂存区 |
| 提交 | `git reset HEAD~1` | 撤销提交，改动退回工作目录 |
| 提交 | `git reset --hard HEAD~1` | 撤销提交并丢弃改动（危险） |
| 提交 | `git commit --amend` | 修正上一次提交（仅限未推送） |
| 已推送历史 | `git revert <hash>` | 反向提交撤销，不改历史 |
| 未跟踪文件 | `git clean -n` → `git clean -f` | 预演后删除未跟踪文件（不可恢复） |
| 一切 | `git reflog` | 找回"丢失"的提交 |

> [!danger] 铁律
> **未推送的提交**可用 reset / amend / rebase 改写；**已推送的提交**只能用 revert 追加式撤销。改写公共历史前必读 [[Git/Git 学习笔记#11.6 黄金法则：不重写公共历史|黄金法则]]。

→ [[Git/Git 学习笔记#8.1 撤销地图：按区域选择命令|撤销地图]] · [[Git/Git 学习笔记#8.3 git reset：三种模式详解|reset 三模式]]

---

## 分支

```bash
git branch                        # 列出分支
git branch <name>                 # 创建分支
git switch <name>                 # 切换分支
git switch -c <name>              # 创建并切换
git branch -v / -vv               # 查看指向 / 含上游领先落后信息
git branch --merged / --no-merged # 筛选已合并 / 未合并分支
git branch -d <name>              # 删除已合并分支
git branch -D <name>              # 强制删除未合并分支（危险）
git branch -m <新名>              # 重命名当前分支
```

→ [[Git/Git 学习笔记#9. 分支：指针模型与日常操作|分支详解]]

---

## 合并、变基与挑选

```bash
git merge <branch>                # 合并到当前分支（可快进则快进）
git merge --no-ff <branch>        # 强制生成合并提交
git merge --ff-only <branch>      # 仅允许快进，否则拒绝
git merge --squash <branch>       # 并入暂存区，不生成合并提交
git merge -X ours|theirs <branch> # 冲突时自动取某一侧（慎用）
git merge --abort                 # 放弃合并
git rebase <base>                 # 将当前分支重放到 base 之上
git rebase -i HEAD~3              # 交互式整理最近 3 条提交
git rebase --continue / --skip / --abort   # 变基中的继续 / 跳过 / 放弃
git commit --fixup=<hash>         # 创建修正提交
git rebase -i --autosquash <起点> # 自动压缩 fixup!/squash! 提交
git cherry-pick <hash>            # 复制指定提交到当前分支
git cherry-pick --abort           # 放弃挑选
```

> [!danger] 黄金法则
> 永远不要在**已推送到公共分支**的提交上 rebase / amend / reset --hard——会改写历史，破坏他人工作基础。确需强推时只用 `git push --force-with-lease`。详见 [[Git/Git 学习笔记#11.6 黄金法则：不重写公共历史|黄金法则]]。

→ [[Git/Git 学习笔记#10. 合并与冲突处理|合并与冲突]] · [[Git/Git 学习笔记#11. 变基：线性历史的艺术|变基]] · [[Git/Git 学习笔记#15.1 cherry-pick：精选提交|cherry-pick]]

---

## 储藏、标签、排错与多工作区

```bash
# 储藏 stash
git stash / git stash -u          # 储藏改动 / 连未跟踪文件一起
git stash list / show -p          # 查看储藏列表 / 内容
git stash pop / apply / drop      # 恢复并删除 / 仅恢复 / 删除

# 标签 tag
git tag -a v1.0.0 -m "说明"       # 附注标签（推荐）
git push origin v1.0.0 / --tags   # 推送单个 / 全部标签
git tag -d v1.0.0                 # 删除本地标签
git push origin --delete v1.0.0   # 删除远程标签

# 二分排错 bisect
git bisect start && git bisect bad && git bisect good <旧版本>
git bisect good|bad               # 反复标记直到定位
git bisect reset                  # 退出

# 多工作区 worktree
git worktree add ../hotfix -b hotfix   # 并行检出新分支
git worktree list / remove ../hotfix   # 列出 / 移除
```

→ [[Git/Git 学习笔记#15.2 stash：临时保存未完成的工作|stash]] · [[Git/Git 学习笔记#15.3 tag：为历史打上锚点|tag]] · [[Git/Git 学习笔记#15.4 bisect：二分定位问题提交|bisect]] · [[Git/Git 学习笔记#15.5 worktree：同时维护多个工作目录|worktree]]

---

## 内部原理与仓库体检

```bash
git cat-file -t <hash>             # 查看对象类型（blob/tree/commit/tag）
git cat-file -p HEAD               # 查看提交对象内容
git ls-tree HEAD                   # 列出根目录树
git rev-parse HEAD                 # HEAD 指向的提交哈希
git fsck                           # 校验对象库完整性
git gc / git maintenance run       # 垃圾回收 / 计划维护
```

> [!note] 核心模型回顾
> **快照**：每次提交保存全部文件状态；**三区域**：工作目录 → add → 暂存区 → commit → 仓库；**分支**：指向提交的可移动指针；**对象**：blob（文件）/ tree（目录）/ commit（提交）/ tag（标签），以内容哈希寻址。

→ [[Git/Git 学习笔记#2. 核心心智模型：快照、三种状态与三个区域|心智模型]] · [[Git/Git 学习笔记#16. Git 内部原理：对象模型与引用|内部原理]]

---

## 团队协作（GitHub Flow）

```bash
git switch main && git pull --ff-only    # 1. 从最新主干出发
git switch -c feature/功能名             # 2. 创建功能分支
# ……小步提交……
git push -u origin feature/功能名        # 3. 推送分支
# 4. 平台网页发起 Pull Request → 审查与 CI → 合并进 main
git switch main && git pull              # 5. 本地同步
git branch -d feature/功能名             # 6. 清理本地分支
git push origin --delete feature/功能名  # 7. 清理远程分支（或平台侧删除）
```

→ [[Git/Git 学习笔记#14.2 GitHub Flow：轻量协作流程|GitHub Flow]] · [[Git/Git 学习笔记#14.4 Pull Request 的最佳实践|PR 实践]] · [[Git/Git 学习笔记#14.5 平台侧的三种合并方式|三种合并方式]]

---

## 进阶工具

```bash
# 钩子 hooks：.git/hooks/ 下脚本去 .sample 即启用；共享用 core.hooksPath
# 签名提交
git commit -S -m "签名提交"                 # GPG/SSH 签名（配置见笔记）
git log --show-signature                    # 验证签名

# 子模块 submodule
git submodule add <url> <目录>
git submodule update --init --recursive     # 克隆后必须初始化
git clone --recurse-submodules <url>        # 一步到位的克隆

# 大文件 Git LFS
git lfs install && git lfs track "*.mp4"

# 打包与迁移
git archive --format=zip -o a.zip <tag>     # 导出干净源码包
git bundle create repo.bundle --all         # 离线打包整个仓库

# 移除历史中的敏感信息
git filter-repo --invert-paths --path secret.txt
git push --force-with-lease --all           # 重写后强制推送
```

→ [[Git/Git 学习笔记#18.1 Git 钩子：事件驱动的自动化|钩子]] · [[Git/Git 学习笔记#18.2 提交签名：GPG 与 SSH|签名]] · [[Git/Git 学习笔记#18.3 子模块：管理嵌套仓库|子模块]] · [[Git/Git 学习笔记#18.4 Git LFS：大文件支持|LFS]] · [[Git/Git 学习笔记#17.2 从历史中彻底移除敏感信息|清除敏感信息]]

---

## 常见报错速查

| 报错 | 原因 | 解决 |
|------|------|------|
| `Please tell me who you are` | 未配置身份 | `git config --global user.name/email` |
| `not a git repository` | 不在仓库内 | `cd` 到仓库或 `git init` / `git clone` |
| `CONFLICT` | 同处修改冲突 | 编辑冲突文件 → `git add` → `git commit` |
| `You have not concluded your merge` | 上次合并未完成 | `git merge --abort` 或完成冲突提交 |
| `local changes would be overwritten` | 切换被未提交改动阻挡 | 先 `git commit` 或 `git stash` |
| `! [rejected] (non-fast-forward)` | 远程有本地缺失的提交 | `git pull` → 解决冲突 → `git push` |
| `refusing to merge unrelated histories` | 无共同祖先 | 确认后加 `--allow-unrelated-histories` |
| `HEAD detached` | 检出了标签/提交 | `git switch -c 新分支` 或 `git switch main` |
| `Permission denied (publickey)` | SSH 未配置好 | 检查公钥、`ssh -T git@github.com` |
| `SSL certificate problem` | 证书不受信任 | 修复证书；临时 `http.sslVerify false`（慎用） |
| 中文文件名乱码 | 转义显示 | `git config --global core.quotepath false` |
| `LF will be replaced by CRLF` | 换行符转换提示 | 团队用 `.gitattributes` 统一；个人可设 autocrlf |
| 误提交敏感信息 | 密钥进了历史 | 先吊销 → filter-repo/BFG → `--force-with-lease` |

→ [[Git/Git 学习笔记#19. 常见问题排查|问题排查全章]]

---

## 完整教程

想系统学习，从第一章开始读：[[Git/Git 学习笔记]]
