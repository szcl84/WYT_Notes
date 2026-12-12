# WYT_Notes · 学习笔记库

> 数学（微积分 / 线性代数）与 C 语言的学习笔记。以 Obsidian 风格的 `[[双链]]` 组织，每科一份 `MOC.md` 作总索引。

## 目录结构

```
WYT_Notes/
├─ README.md                          ← 本文件：全库地图
├─ .gitignore                         ← Git 忽略清单（.venv、编译产物……）
├─ .gitattributes                     ← 换行符规范化规则
├─ git-setup.ps1                      ← 一键初始化 Git 版本库
├─ .vscode/                           ← 编辑器配置（C 编译任务等）
├─ .venv/                             ← Python 虚拟环境（不进版本库）
├─ Mathematics/
│  ├─ Calculus/
│  │  ├─ 普林斯顿微积分读本(Adrian_Banner).pdf
│  │  ├─ 普林斯顿微积分读本目录.md
│  │  └─ Notes/
│  │     ├─ MOC.md                    ← 微积分笔记总索引
│  │     └─ 第1章·… ～ 第14章·… .md
│  └─ Linear Algebra/
│     ├─ 线性代数导论(Gilbert_Strang).pdf
│     ├─ 线性代数导论目录.md
│     └─ Notes/
│        ├─ MOC.md                    ← 线代笔记总索引
│        ├─ 第1章·向量引论.md
│        ├─ 第2章·线性方程组的求解.md
│        ├─ 第3章 向量空间与子空间.md
│        ├─ 第4章 正交性.md
│        └─ 第一章补充.md
└─ C_Language/
   ├─ Books/                          ← 《C Primer Plus》《C语言程序设计：现代方法》
   ├─ Code/                           ← test.c、test.drawio
   ├─ .vscode/                        ← C 编译器路径
   ├─ ACM_Preparation/                ← ACM 赛前十天集训（README + notes/ + practice/）
   └─ Notes/
      ├─ inventory.md                 ← C 语言笔记索引
      ├─ 第 1 周 ～ 第 14 周.md
      ├─ .vscode/                     ← C 构建 / 调试配置
      └─ output/                      ← 编译产物（不进版本库）
```

## 学习进度

| 科目 | 教材 | 进度 | 下一站 |
| ---- | ---- | ---- | ---- |
| 微积分 | 普林斯顿微积分读本 | 第 1–14 章 ✅ | 第 15 章 积分 |
| 线性代数 | 线性代数导论（Strang） | 第 1–4 章 ✅ | 第 5 章 行列式 |
| C 语言 | C Primer Plus / 现代方法 | 第 1–14 周 ✅ | 待定 |

## 命名与书写约定

- 章笔记文件名：`第N章·标题.md`（阿拉伯数字 + 间隔号 `·`）
- 周笔记文件名：`第N周.md`
- 每科一份总索引 `MOC.md`；教材原始目录另存为 `…目录.md`
- frontmatter 统一字段：`title / tags / date / status / chapter / textbook`
- 公式一律 LaTeX：行内 `$...$`，独立 `$$...$$`

## 环境

- C 编译器：`D:\mingw64`（gcc / gdb），配置见 `.vscode/`
- Python：`.venv/`（已排除出版本库）

## 版本控制（Git）

首次初始化（只需运行一次）：

```powershell
powershell -ExecutionPolicy Bypass -File .\git-setup.ps1
```

之后日常三步：`git add -A` → `git commit -m "说明"` →（若已配置远程）`git push`。

## 待整理

- [ ] **线代笔记命名不统一**：`第3章 向量空间与子空间.md`、`第4章 正交性.md` 用的是空格，`第一章补充.md` 用的是中文数字，与其余 `第N章·标题.md` 不一致。建议在 Obsidian 里按 `F2` 重命名——它会自动更新全库双链。
- [ ] **C 语言配置分散在三处**：根目录 `.vscode/`、`C_Language/.vscode/`、`C_Language/Notes/.vscode/`。单一文件夹工作区只会读取根目录那一个，另外两处形同虚设。
