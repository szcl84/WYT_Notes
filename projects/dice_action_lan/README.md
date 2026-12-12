# way to be lord · 褪色者的合作远征

以《艾尔登法环》为背景、靠 D20 掷骰决定成败的**局域网多人合作闯关**游戏。

- 2~4 名玩家在同一局域网内联机；**单人模式同样配平过，一个人也能通关**；
- 服务器权威：所有骰值、命中、闪避、伤害、分赃都由服务端生成；
- 五层关卡，第 3 层四选一精英 Boss（开局随机后整局固定），第 5 层「拉达冈与艾尔登之兽」两阶段两条血条；
- 全部数值外置在 `classes.json` / `levels.json`，改 JSON 即可调整，不用动 Python。

---

## 0. 环境假设与确认清单

下面是**开发与测试时的假设**，请对照你的机器确认：

| 项目 | 假设值 | 需要你确认 |
| --- | --- | --- |
| 操作系统 | Windows 10 / 11 | ☐ |
| Python | 3.10 及以上 | ☐ 运行 `python --version` |
| pygame | 已安装（`pygame` 或 `pygame-ce`） | ☐ 运行 `python -c "import pygame"` |
| 客户端显示 | 有桌面环境（能开窗口） | ☐ |
| 网络 | 同一局域网，能互 ping | ☐ |

> **本仓库实测环境**：Windows 10 Home 25H2 + Python **3.14.8** + **pygame-ce 2.5.8**。
> Python 3.14 目前**没有**官方 `pygame` 的预编译包，必须装 `pygame-ce`（导入名同样是 `pygame`）：
>
> ```powershell
> python -m pip install pygame-ce
> ```
>
> Python 3.13 及更早版本用 `pygame` 即可：`python -m pip install pygame`。

---

## 1. 文件树

```
dice_action_lan/
├─ config.py            # 端口、路径、协议常量、界面配色
├─ classes.json         # 三个职业（血/攻/巧/甲）
├─ levels.json          # 5 层、事件池、精英 Boss 池、两阶段首领、机制数值
├─ levels.py            # 读取 + 校验两个 JSON，报错清晰
├─ rules.py             # D20、命中、闪避、取整、分赃、Boss 机制
├─ protocol.py          # JSON 行协议（一消息一行，\n 结尾）
├─ server.py            # 权威服务端（无界面）
├─ client.py            # pygame 客户端
├─ backgrounds.py       # 背景图加载/程序化生成/缓存
├─ assets/
│  └─ backgrounds/      # 背景图放这里（自带 README 说明键名）
├─ start_server.bat     # 双击启动服务端（自动寻找或自建 Python 环境）
├─ start_client.bat     # 双击启动客户端
├─ _launch.bat          # 上面两个共用的启动逻辑，不必直接运行
├─ README.md            # 本文件
└─ tools/               # 开发自测工具，玩游戏用不到
   ├─ selftest.py       #   规则单元自检（42 项）
   ├─ playtest.py       #   假客户端自动打完整局
   ├─ client_smoke.py   #   真客户端代码路径端到端测试
   ├─ balance.py        #   数值配平器：不开界面跑上千局测胜率
   └─ shot.py           #   离屏渲染界面截图
```

---

## 2. 安装

**推荐：什么都不用装，直接双击 `start_server.bat` / `start_client.bat`。**

启动脚本会按顺序自己找能用的 Python：本文件夹的 `.venv` → 上一层的 `.venv` → 已安装的 Python
（`%APPDATA%\uv\python`、`%LOCALAPPDATA%\Programs\Python`、`%ProgramFiles%\Python*`）→ PATH 上的
`python` / `python3` / `py`，并且**逐个试 `import pygame`**，只认真正能跑的。

若一个都没有，它就在**本文件夹内**自建 `.venv` 并安装 `pygame-ce`（首次约 1 分钟，需联网），
之后每次启动就直接用这个 `.venv`，不再联网。

所以：**把文件夹拷到任何地方（桌面、U 盘、别的电脑）都能双击运行。**

手动安装（可选，想用自己的环境时）：

```powershell
cd dice_action_lan
python -m pip install pygame-ce      # 或：python -m pip install pygame
```

> 如果 `python` 打不开（Microsoft Store 的假 python），用你的虚拟环境解释器，例如：
> `..\.venv\Scripts\python.exe -m pip install pygame-ce`

---

## 3. 本机双开测试（先验证功能）

需要开 **3 个** PowerShell 窗口。

**窗口 1 — 启动服务端**

```powershell
cd dice_action_lan
python server.py
```

看到这些就算成功：

```
服务端已启动，监听 0.0.0.0:50007
职业 3 个；关卡 5 层；事件 8 个；精英 Boss 4 个
本机测试：客户端填 127.0.0.1，端口 50007
局域网测试：客户端填 192.168.x.x
```

**窗口 2 — 玩家 A**

```powershell
cd dice_action_lan
python client.py
```

在弹出的窗口里：名字随便填，**IP 填 `127.0.0.1`**，端口 `50007`，点「连接服务器」→ 点一张出身卡 → 点「准备出发」。

**窗口 3 — 玩家 B**

重复一次，名字换一个，同样连 `127.0.0.1`。

两人都点「准备出发」后，服务端自动开局。

### 这一局里应当看到

- 顶部显示「第 1/5 层」、「本局精英：xxx」（开局就定下，整局不变）；
- 中间是道中事件（掷骰 / 选择 / 领取），只有当前玩家能按按钮；
- 事件处理完轮到下一位玩家；
- 战斗时按「攻击」，全员依次出手，之后 Boss 反击（自动全体掷闪避）；
- **每次掷骰都会弹出骰子动画**：骰子先快速翻转，停下后显示点数、难度与成败，点击或按空格可跳过；
- 第 3 层遇到开局定下的精英 Boss；
- 第 5 层拉达冈血条清空后，艾尔登之兽以满血现身；打空后全屏显示「★ 全队通关 ★」。

---

## 4. 局域网测试（两台电脑）

**第一步：主机查自己的局域网 IP**

```powershell
ipconfig
```

找「无线局域网适配器 WLAN」或「以太网」下的 **IPv4 地址**，形如 `192.168.1.23`。

（服务端启动时也会自己打印候选 IP，直接抄那行也行。）

**第二步：放行防火墙端口 50007**

以**管理员**身份打开 PowerShell：

```powershell
New-NetFirewallRule -DisplayName "DiceActionLAN 50007" -Direction Inbound `
  -Protocol TCP -LocalPort 50007 -Action Allow
```

或者：Windows 安全中心 → 防火墙和网络保护 → 高级设置 → 入站规则 → 新建规则 → 端口 → TCP 50007 → 允许。

**第三步：另一台电脑连过来**

客户端 IP 填主机的局域网 IP（如 `192.168.1.23`），端口 `50007`。

**第四步：先 ping 一下**

```powershell
ping 192.168.1.23
```

ping 不通就先解决网络（同一个 Wi-Fi？路由器是否开了 AP 隔离？）。

---

## 5. 改 JSON 就能改游戏

### 5.1 `classes.json` — 职业

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | 字符串 | 唯一标识，客户端内部用它传递 |
| `name` | 字符串 | 显示名 |
| `hp` | 整数 ≥1 | 最大血量 |
| `attack` | 整数 ≥0 | 基础攻击（命中时的伤害基数） |
| `dexterity` | 整数 ≥0 | 灵巧。闪避判定时从敌人闪避难度里扣掉；分赃平局时比大小 |
| `armor` | 整数 ≥0 | 初始护甲（提示词要求全部为 0） |
| `desc` | 字符串 | 大厅里的一句话介绍 |

加职业：往 `classes` 数组里加一项即可，客户端会自动多出一张卡。

### 5.2 `levels.json` — 关卡、事件、Boss

顶层结构：

| 键 | 说明 |
| --- | --- |
| `meta.min_players` / `max_players` | 最少/最多人数（1~8） |
| `meta.damage_rounding` | `"plus_one"`（默认，提示词原规则）或 `"floor"`（纯向下取整，宽松些） |
| `meta.party_scaling` | **按人数缩放**：`{ "1": {enemy_hp, enemy_attack, player_hp}, "2": {...} …}`，见第 10 节 |
| `items` | 道具表。`attack_multiplier` 是攻击倍率（碎片 = 1.5） |
| `events` | 道中事件表，键是事件 id |
| `battles` | 普通战斗敌人 |
| `bosses` | 第 3 层精英 Boss 池 |
| `final_boss` | 第 5 层首领，`phases` 数组，每个元素是一个阶段 |
| `floors` | 五层结构 |

**事件对象**

| 字段 | 说明 |
| --- | --- |
| `name` / `text` | 标题与描述 |
| `kind` | `check`（掷骰判定）、`choice`（二选一）、`rest`（直接领取） |
| `dc` | `check` 类事件的判定难度（1~20） |
| `success` / `failure` | `{text, effects[]}`，判定成功/失败时执行 |
| `options[]` | `choice` 类事件的选项：`{key, label, effects[]}`，或 `{key, label, roll:{dc,success,failure}}` |
| `effects[]` | 效果数组，见下表 |

**效果 `effects` 的类型**

| `type` | 字段 | 作用 |
| --- | --- | --- |
| `stat_buff` | `target`(actor/team)、`stat`(armor/attack)、`value`、`scope`(run/floor) | 加护甲或攻击 |
| `heal` | `target`、`value` | 回血（不超过上限） |
| `damage` | `target`、`value` | 直接扣血（不吃护甲减免） |
| `loot` | `item` | 触发分赃：存活成员各掷 D20 决定归属 |
| `none` | — | 什么都不做 |

**普通战斗 / Boss 对象**

| 字段 | 说明 |
| --- | --- |
| `name` / `hp` / `attack` | 名称、血量、攻击 |
| `hit_dc` | 玩家命中它所需的 D20 点数 |
| `dodge_dc` | 它反击时，玩家闪避所需点数（会先减去玩家灵巧） |
| `mechanics[]` | 机制数组，见下一节 |

**楼层**

| 字段 | 说明 |
| --- | --- |
| `floor` / `name` | 层数与层名 |
| `kind` | `normal`（普通）/ `elite`（精英）/ `final`（首领） |
| `event_count` | `[最小, 最大]`，本层道中事件个数在这区间随机 |
| `event_pool` | 本层可用事件 id 列表 |
| `battle_pool` | `normal` 层用：普通战斗 id 列表（随机抽一场） |
| `boss_pool` | `elite` 层用：精英 Boss id 列表（**开局随机抽一个，整局固定**） |

### 5.3 机制类型速查（`mechanics[]`）

| `type` | 所需字段 | 含义 |
| --- | --- | --- |
| `on_dodge_fail_extra_damage` | `value` | 玩家闪避失败时，额外受 `value` 点伤害（不吃护甲，也不吃自然 1 的翻倍） |
| `on_player_nat1_damage` | `value` | 玩家命中掷出自然 1 时，该玩家额外受 `value` 点伤害 |
| `attack_bonus_every_n_turns` | `every`, `bonus`, `duration_turns` | 每第 `every` 回合，攻击 +`bonus`，持续 `duration_turns` 回合 |
| `hit_dc_bonus_below_hp_pct` | `pct`, `bonus` | 血量**首次**低于 `pct`% 时，命中难度 +`bonus`，此后一直有效 |
| `dc_mod_below_hp_pct` | `pct`, `hit_dc`, `dodge_dc` | 血量首次低于 `pct`% 时，命中/闪避难度变化（可为负），此后一直有效 |
| `revive_once_at_hp` | `hp` | 血量归零时以 `hp` 点血复活一次 |
| `aoe_d20_check_every_n_turns` | `every`, `threshold`, `damage` | 每第 `every` 回合，全体各掷 D20，低于 `threshold` 者受 `damage` 点伤害（不吃护甲） |
| `attack_bonus_below_hp_pct` | `pct`, `bonus` | 血量首次低于 `pct`% 时，攻击 +`bonus`，此后一直有效 |

加新机制：在 `levels.MECHANIC_TYPES` 里登记类型，在 `rules.BossRuntime` 里加一个分支即可。

---

## 6. 判定规则（与提示词逐条对应）

1. **命中**：玩家掷 D20，`≥ hit_dc` 即命中，伤害 = 攻击值（含碎片加成）。
2. **闪避**：每次全员出手后 Boss 反击一次，攻击全体；每人掷 D20，`≥ (dodge_dc − 灵巧)` 即完全免伤。
3. **闪避失败的伤害** = `Boss 攻击 − 护甲`，按取整规则处理。
4. **自然 20**：命中判定必中且伤害 ×2；闪避判定必闪。
   **自然 1**：命中判定必失；闪避判定必中且伤害 ×2。
5. **取整规则**：向下取整；若取整后与原数相等则 +1。
   - 例：`3 × 2 = 6.0` → 6，与 6.0 相等 → **7**
   - 例：`3 × 1.5 = 4.5` → **4**
   - 例：Boss 攻击 4、护甲 0 → 4 → **5**
   - 这一条让「整数结果」也至少产生 1 点变化，是提示词锁定的行为。若你想改成纯向下取整，把 `levels.json` 的 `meta.damage_rounding` 改成 `"floor"` 即可（服务端启动日志会打印当前口径）。
6. **碎片**：攻击伤害 ×1.5，按上面的取整规则。
7. **分赃**：存活成员各掷 D20，点数最大者得；平局灵巧高者得；仍平局则重掷，直到分出胜负。死亡玩家不参与，复活后可参与后续分赃。

**死亡与复活**

- 单人：血量归零即游戏结束；
- 多人：全员倒下才结束；若剩下的人打赢了 Boss，倒下的队友满血复活，可继续冒险，但不参与「救活他们的那一场」的分赃。

### 6.1 骰子动画怎么来的

骰值**只在服务端产生**。每次广播时，服务端把这一批掷骰打包进 `state.dice`：

```json
{
  "dice": {
    "seq": 12,
    "rolls": [
      {"pid": 1, "name": "阿尔法", "kind": "命中", "roll": 17, "dc": 12, "ok": true, "note": ""},
      {"pid": 2, "name": "贝塔", "kind": "闪避", "roll": 1,  "dc": 9,  "ok": false, "note": "自然 1"}
    ]
  }
}
```

- `seq` 每批递增，客户端据此判断「有新骰子要播」；
- `kind` 是用途（命中 / 闪避 / 判定 / 分赃 / Boss 机制名）；
- `ok` 决定动画边框颜色：绿=成功、红=失败、金=无成败（分赃点数）。

客户端（`client.py` 的 `DiceOverlay`）把它们排成队列，一颗一颗播放：先快速翻动数字，
停下时弹一下并给出大字点数，下方写明「需要 D20 ≥ X」与成败。一次来很多颗时
（例如四人各自闪避）会自动加速；点击或空格可整批跳过。

要让某处掷骰也上动画，只需在服务端对应位置调用：

```python
self.record_roll(pid, name, "判定", roll, dc, ok, note)
```

`broadcast()` 会自动把这一批打包发出去。

### 6.2 背景图

每进入一个新场景，服务端会给出一个 `bg` 键名，客户端据此换背景：

| 键名 | 何时出现 |
| --- | --- |
| `title` | 连接界面 / 大厅 |
| `floor_1` … `floor_5` | 进入该层（还没遇到具体事件时） |
| `boss_malenia` 等 | 遭遇某个敌人或精英 Boss（`boss_` + 其 id） |
| `event_merchant` 等 | 某个道中事件（`event_` + 事件 id） |
| `final_phase_1` / `final_phase_2` | 最终 Boss 的两个阶段 |
| `victory` / `defeat` | 结局 |

**换背景有三种办法，任选其一：**

1. **文件名直接对齐键名**（最省事）：

```
assets/backgrounds/title.jpg            标题/大厅
assets/backgrounds/boss_malenia.jpg     遇到玛莲妮亚
assets/backgrounds/event_merchant.png   遇到神秘商人
```

2. **改 `map.json`**（推荐，适合中文文件名或一张图给多个场景用）：

```json
{
  "title": "我的封面.png",
  "boss_malenia": "玛莲妮亚.jpg",
  "floor_3": "王城.jpg"
}
```

`map.json` 改完存盘即生效，无需重启客户端（背景缓存会按文件修改时间自动刷新）。

3. **在 `levels.json` 里改键名**：

```json
{ "id": "malenia", "background": "my_malenia_pic", ... }
```

事件、Boss、楼层对象都支持 `background` 字段。

支持 `.png/.jpg/.jpeg/.webp/.bmp`，建议不小于 1280×720。图会自动等比缩放并居中裁切，不会变形。
文件名只要**包含**键名也会被采用（例如 `boss_malenia_01.jpg`）。

**已随包附带一套 CC0 公有领域油画**（17 幅，见 `assets/backgrounds/CREDITS.txt`），
覆盖全部 28 个场景键 —— 因此不开任何设置就有真画可看。想换掉，照上面三种办法覆盖即可。

**想让背景更明显 / 更收敛**，改 `config.py` 两个数字：

| 常量 | 默认 | 作用 |
| --- | --- | --- |
| `BG_DIM` | 64 | 整幅背景压暗量（0~255）。越小背景越亮越抢眼 |
| `GLASS_ALPHA` | 74 | 面板底色不透明度。越小背景越透，文字对比越低 |

面板本身用「磨砂玻璃」：取背景的轻度虚化版做底，再按该场景的平均亮度**自适应**压暗 ——
亮场景（如 `victory` 的破晓）压得重，暗场景（如 `final_phase_1` 的地穴）压得轻，
所以无论换什么图，文字都读得清。


**没有放图的键名**，游戏会用程序生成的暗色景致（渐变天空 + 雾光 + 远山剪影 + 星尘）代替，
每张都由键名哈希决定，各层各事件互不相同，不影响游玩。

> **关于素材版权**：官方游戏美术（封面、立绘、截图）的版权属于 FromSoftware / Bandai Namco。
> 「不发布」「没有商业价值」在法律上不构成授权。请使用你自己拍摄/绘制、或明确允许使用
> （CC0、CC-BY 等）、或你已获授权的图片。代码本身不附带任何第三方美术资源。

---

## 7. 常见报错与排查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'pygame'` | 没装 | `python -m pip install pygame-ce` |
| `pip` 装 pygame 时报 `Failed building wheel` / `msvccompiler` | Python 3.14 没有官方预编译包 | 改装 `pygame-ce` |
| `端口 50007 绑定失败` | 端口被占用 / 权限不足 | 关掉旧的 `server.py`，或换端口：`python server.py --port 50008`（客户端端口同步改） |
| 服务端打出「配置有问题，服务端无法启动」 | JSON 缺文件、语法错、数值越界 | 按提示里给的行列号改 JSON；或运行 `python levels.py` 单独自检 |
| `classes.json 缺少字段 "hp"` 之类 | 漏了必填字段 | 对照第 5 节的字段表补齐 |
| 客户端一直「连接失败」 | IP 填错 / 服务端没开 / 防火墙 | 先用 `ping 主机IP`；确认服务端在跑；放行 50007 |
| 双方都点准备却没开局 | 有人没选职业 | 必须先点一张出身卡，再点「准备出发」 |
| 提示「还没轮到你」 | 抢在别人回合按了按钮 | 等顶部显示「轮到你了」再按 |
| 窗口一闪而过 / 双击完全没反应 | `python` 是 Microsoft Store 的空壳（返回 9009，且不打印任何东西）；或 `.venv` 不在本文件夹附近 | 直接双击 `start_*.bat`：它会自动找能用的 Python，找不到就在本文件夹自建 `.venv` |
| 把文件夹搬到别处（如桌面）后打不开 | 原先用的 `.venv` 在上一层目录，没跟着复制；脚本退回空壳 python | 同上——双击 `start_*.bat`，第一次会自动建 `.venv`（需联网） |
| 窗口一闪而过 | 在 IDE 里直接运行、控制台关了 | 用 PowerShell 窗口运行 `python client.py`，看真实报错 |
| 中文显示成方块 | 系统缺微软雅黑 | 装一次「微软雅黑」字体，或改 `config.py` 的 `FONT_CANDIDATES` |
| 卡在「等待其他玩家行动」 | 当前玩家掉线或最小化 | 该玩家重新开客户端；服务端会把回合转给下一位 |

**调试用参数**

```powershell
python server.py --seed 7          # 固定随机种子，方便复现同一局
python server.py --port 50008      # 换端口
python server.py --levels my.json  # 用另一份关卡文件
python server.py --classes my.json # 用另一份职业文件
```

---

## 8. 开发者自测（可选）

这四个脚本用来验证代码与数值，正常玩游戏不需要。

```powershell
# 规则单元自检：取整、闪避伤害、四个精英 Boss 与最终 Boss 的机制
python tools/selftest.py

# 自动打一整局（假客户端），断言轮转、精英 Boss 固定、二阶段、通关广播
python tools/playtest.py --fast --seed 11 --players 2

# 用真实 client.py 的代码路径跑一遍（离屏渲染，不需要显示器）
python tools/client_smoke.py

# 数值配平：不开界面、不走网络，几十秒跑上百局，直接给胜率
python tools/balance.py --players 1,2,4 --games 40

# 离屏渲染界面截图，看看排版
python tools/shot.py shots
```

`--fast` 会把 Boss 血量临时改成 1（写临时文件，不动 `levels.json`），专门用来验证流程。

不加 `--fast` 就是真实数值。当前基准（`balance.py` 各 100 局）大致是：

| 人数 | 通关率 |
| --- | --- |
| 1 人 | 44%（武士）/ 60%（观星者）/ 57%（祷告师） |
| 2 人 | 52% |
| 3 人 | 63% |
| 4 人 | 64% |

即「中等：能赢，但会输」。想改难度见第 10 节；`balance.py` 可用于验证改动。

---

## 9. 已知限制（按提示词约定，这些没做）

- 没有账号、房间列表、断线重连、观战；
- 没有 3D、动画、音效、存档；
- 不做数据库，所有状态在服务端内存里；
- 中途加入会被拒绝（本局已开始）；
- 玩家掉线时，若轮到他，回合会顺延给下一位；若只剩没人，房间回到大厅。

---

## 10. 单人模式与数值在哪调

### 10.1 单人模式怎么来的

不需要额外开关：**大厅里有几个人，就按几个人配敌**。服务端在开局那一刻锁定人数，
按 `levels.json` 的 `meta.party_scaling` 取一组系数，对敌人和玩家各缩放一次。

```json
"party_scaling": {
  "1": { "enemy_hp": 0.34, "enemy_attack": 1.0, "player_hp": 1.5 },
  "2": { "enemy_hp": 0.62, "enemy_attack": 1.0, "player_hp": 1.18 },
  "3": { "enemy_hp": 0.81, "enemy_attack": 1.0, "player_hp": 1.08 },
  "4": { "enemy_hp": 1.0,  "enemy_attack": 1.0, "player_hp": 1.0 }
}
```

| 字段 | 作用范围 |
| --- | --- |
| `enemy_hp` | 普通敌人、精英、最终 Boss 两阶段的 `hp`，以及「不屈」复活的血量 |
| `enemy_attack` | `attack`，以及机制里的 `attack_bonus_every_n_turns.bonus`、`on_dodge_fail_extra_damage.value`、`on_player_nat1_damage.value`、`aoe_d20_check_every_n_turns.damage` |
| `player_hp` | 玩家血量上限（大厅里换人数会实时重算，卡片上的血量会跟着变） |

只改数值，不动结构与机制；人数在开局后不再变化。

**为什么单人给的敌人血量这么低（0.34）**：一个人只有一份输出，敌人血量若照四人算，
战斗会拖长三四倍，而每回合挨的伤害不会因此减少——最后一定被磨死。
所以血量基本按「人数」等比缩放，再额外给单人一点血量补偿（没有队友兜底、死了没人复活）。

### 10.2 觉得太难 / 太简单

按这个顺序动，改动越小越安全：

1. **只改单人体验**：调 `meta.party_scaling` 里 `"1"` 的 `enemy_hp`（越小越易）与 `player_hp`（越大越肉）；
2. **整体难度**：改 `battles` / `bosses` / `final_boss.phases` 里的 `hp`、`attack`；
3. **想更宽松**：`meta.damage_rounding` 改成 `"floor"`（伤害不再额外 +1），或把 `dodge_dc` 降 1~2；
4. **想更难**：把 `hit_dc` 提 1~2（玩家更打不中），或把 Boss 的 `attack` 提 1。

改完重启 `server.py` 才生效。

**验证别靠感觉**，用配平器：

```powershell
python tools/balance.py --players 1,2,4 --games 60
```

它直接驱动服务端逻辑、不开界面不走网络，几十秒给出胜率与阵亡分布；
`--set 1:enemy_hp=0.30` 可以临时试算而不改文件，满意了再抄回 `levels.json`。

> 判定口径：通关率 ≥92% 太容易、75~92% 偏易、45~75% 中等、20~45% 偏难、<20% 太难。
> 当前四个档位都落在「中等」。

