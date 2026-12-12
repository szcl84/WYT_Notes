# WYT_Notes · 程式設計筆記與專案庫

> C 語言學習筆記、練習與小專案。數學（微積分 / 線性代數）已於 2026-12-12 遷出，另立菈妮的數學工作區：
> `C:\Users\richardo.m.lu\Documents\deepseek-harness\ranni`。

## 目錄結構

```
WYT_Notes/
├─ README.md                 ← 本檔：全庫地圖
├─ environment.md            ← 環境卷軸（編譯、除錯、MCP、路徑速查）
├─ .vscode/                  ← 編輯器配置（gcc 編譯任務、Code Runner）
├─ .venv/                    ← Python 虛擬環境（不進版本庫）
├─ knowledge box/            ← Obsidian 庫：C 語言筆記（庫設定目錄 .WYT_Notes）
│  ├─ 錯題本.md              ← C 語言錯題總錄（1–24 條）
│  └─ C_Language/
│     ├─ Books/              ← 《C Primer Plus》《C语言程序设计：现代方法》
│     ├─ Code/               ← 隨手測試的 .c / .drawio
│     ├─ .vscode/            ← C 編譯器路徑
│     ├─ ACM_Preparation/    ← ACM 賽前十天集訓（README、notes/、practice/、output/）
│     └─ Notes/              ← 第 1–14 週筆記、inventory.md、.vscode/（tasks+launch）
├─ projects/                 ← 可獨立執行的專案
│  ├─ dice_action_lan/       ← 擲骰冒險（Python，客戶端 / 伺服器，assets 與測試工具）
│  ├─ Tic_Tac_Toe/           ← C 井字棋（含 .drawio 流程圖）
│  ├─ 三峡大坝播报/          ← 三峽旅遊見聞 PPT 產生器（python-pptx + 素材）
│  └─ practical-problem-solving/ ← C 練習題（成績冊、公主試煉等）
├─ reference/
│  └─ git/                   ← Git 學習筆記與速查表
├─ scripts/
│  ├─ git-setup.ps1          ← 一鍵 add + commit（自動以倉庫根為工作目錄）
│  └─ steam-keepawake.ps1/.cmd ← Steam 下載時阻止睡眠
├─ agents/                   ← 代理與技能定義（不參與編譯）
│  ├─ ranni_dark_moon_princess.md   ← 菈妮 C 語言代理卷軸（VSCode 用）
│  └─ zhangxuefeng-perspective.SKILL.md
└─ archive/                  ← 停用或待決的散檔（package.json、未命名.base、舊 README）
```

## 學習進度

| 科目 | 教材 | 進度 | 下一站 |
| ---- | ---- | ---- | ------ |
| C 語言 | C Primer Plus / 现代方法 | 第 1–14 週 ✅ | 待定 |

> 數學進度已移至 `ranni/AGENTS.md`。

## 命名與書寫約定

- 週筆記：`第N周.md`；C 語言索引：`inventory.md`。
- 錯題本條目含「現象 / 正解 / 自查」三欄，掛上週次雙鏈（如 `[[第9周]]`）。
- 公式一律 LaTeX：行內 `$...$`，獨立 `$$...$$`；雙鏈用 Obsidian 風格 `[[...]]`。

## 環境

- C 編譯器：`D:\mingw64`（gcc 16.1 / gdb 17.2），配置見 `.vscode/tasks.json`。
- Python：`.venv/`（已排除出版本庫）；`projects/三峡大坝播报` 需 python-pptx、Pillow。
- 細節見 [environment.md](environment.md)。

## 版本控制（Git）

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\git-setup.ps1
```

日常三步：`git add -A` → `git commit -m "说明"` →（若已配置遠端）`git push`。

## 未決

- [ ] C 語言配置仍分散三處：根 `.vscode/`、`knowledge box/C_Language/.vscode/`、`.../Notes/.vscode/`。單一資料夾工作區只讀根目錄那一個。
- [ ] `projects/dice_action_lan` 尚未納入版本庫（目前為未跟蹤目錄）。
- [ ] `agents/zhangxuefeng-perspective.SKILL.md` 與本庫無關，暫存於此，待另置。
