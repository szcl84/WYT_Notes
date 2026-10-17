# ACM 赛前集训（约十天）

> 环境与工具链以 [../../../environment.md](../../../environment.md) 为准；本目录位于 `knowledge box/C_Language/` 下，随主库一同纳入版本控制。

## 一、目标

月赛 10 分，四场里权重最低，但**缺考归零**。只有三条：

1. **完赛**——四场一场不缺。
2. **稳过 1~2 题**——把最熟的那道一次写对。
3. **不爆罚时**——想不清楚的题不轻易提交。

明确不做：堆算法专题、背模板、写超出十天掌握范围的东西。

## 二、编译纪律

比赛那台机器可能是 Code::Blocks / Dev-C++ / Visual C++ 6.0，编译器可能是 GCC 4.9.2，也可能是 1998 年的 MSVC。**练习必须落在三者都能过的子集里**，否则会出现「本机跑通、机房编译失败」这种最亏的死法。

```bash
g++ -std=c++98 -pedantic-errors -Wno-long-long -Wall -Wextra 源文件.cpp -o output/程序名.exe && output/程序名.exe
```

| 参数 | 作用 |
| --- | --- |
| `-std=c++98` | 压到最低公分母 |
| `-pedantic-errors` | 把 C++11 扩展从警告升级为**硬错误**（花括号初始化、`auto`、范围 for 都会当场报错） |
| `-Wno-long-long` | 唯一让步：`long long` 在 C++98 里是扩展，但竞赛躲不开（溢出防线），放行 |
| `-Wall -Wextra` | 零警告才算过 |

**警告当错误处理**：先查原因，不许用强转或 `(void)` 硬压。

> [!warning] 让步的代价
> 若那台机器真是 VC6，`long long` 照样不认（VC6 只认 `__int64`）。见 §五。

## 三、禁写清单

| 禁写 | 换成 |
| --- | --- |
| `#include <bits/stdc++.h>` | `#include <iostream>` + 各容器单独 include |
| `auto x = ...` | 写出类型 |
| `for (int x : v)` | `for (int i = 0; i < (int)v.size(); i++)` |
| `vector<int> v{1, 2, 3}` | 逐个 `push_back` |
| `for (int i = 0; ...)` 之后又声明一次 `i` | 循环外先声明一次（VC6 无循环作用域） |

## 四、十天路线

日期按「比赛在 10/25 前后」推算，**确切日期未定，赛程一变整体挪动**。

| 天 | 内容 | 笔记 | 状态 |
| --- | --- | --- | --- |
| 1 | C++ 基础语法、`cin`/`cout` | [01](notes/01_cpp_basics.md) | 〘进行中〙 |
| 2 | `vector`（含 `size_t` 符号问题） | [02](notes/02_stl_containers.md) | 〘待补〙 |
| 3 | 越界、符号、溢出系统梳理 | [03](notes/03_bounds_and_overflow.md) | 〘待补〙 |
| 4 | `sort` + 比较函数 | [02](notes/02_stl_containers.md) | 〘待补〙 |
| 5 | `string` | [02](notes/02_stl_containers.md) | 〘待补〙 |
| 6 | `map` / `set` | [02](notes/02_stl_containers.md) | 〘待补〙 |
| 7 | `stack` / `queue` / `pair` | [02](notes/02_stl_containers.md) | 〘待补〙 |
| 8 | 基础算法题型与套路 | [04](notes/04_basic_algorithms.md) | 〘待补〙 |
| 9 | 限时模拟（自测罚时） | — | 〘待补〙 |
| 10 | 复盘、固化自己的模板 | — | 〘待补〙 |

**每天 1~2 小时。** 讲解只写到当前进度的下一节，不预写未到的章节。

## 五、比赛当天第一件事

**先确认那台机器的编译器是什么。** 三种情况三条路：

| 环境 | 打法 |
| --- | --- |
| Code::Blocks / Dev-C++（MinGW GCC） | 按本目录练的写，STL 全可用。Code::Blocks 的编辑器与构建日志最接近 VS Code 习惯，首选 |
| Visual C++ 6.0 | **放弃 STL，改用 C 写**。前 10 周的 C 功底就是这里的退路 |

VC6 的 STL 是 1998 年的残缺实现，跟它纠缠不划算。会 C 的人在那种机器上反而占便宜。

## 六、目录

| 路径 | 用途 |
| --- | --- |
| `notes/00_cheatsheet.md` | 速查：C→C++ 差异、容器 API、检查清单 |
| `notes/01_cpp_basics.md` | C++ 基础语法 |
| `notes/02_stl_containers.md` | C with STL：六件套容器 |
| `notes/03_bounds_and_overflow.md` | 越界·符号·溢出（弱项专题） |
| `notes/04_basic_algorithms.md` | 基础算法题型与套路 |
| `practice/` | 练习空壳：只有题目与约束，没有答案 |

## 关联

- 环境事实：`../../../environment.md`
- 笔记约定：`../../../environment.md` §8
- 赛制原始信息：`C:\Users\HaruTKFBR\Desktop\ACM信息.md`
- 学习进度：记忆档案 `coding.jsonl`（由 `memory-coding` MCP 服务器维护）
