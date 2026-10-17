# 02 C with STL：六件套容器

> 前置：[01](01_cpp_basics.md)。编译命令见 [../README.md](../README.md) §二。
> 速查表在 [00_cheatsheet.md](00_cheatsheet.md)；本节讲**为什么**。

竞赛推荐 C++ 而不是 C，核心就是 STL——现成的数据结构与算法库。不会 STL，每道题都要手写数据结构和排序，时间根本不够。

六件套：`vector`、`string`、`sort`、`map`/`set`、`stack`/`queue`。**入门题九成踩在这六样上。**

## 1. `vector`：可变数组

### 1.1 它解决什么问题

回忆 C 里最扎手的三根刺：

```c
int *a = malloc(n * sizeof(int));
```

- **数组不记得自己有多长** → `n` 得随身带着传，传错了编译器一声不吭。
- **想变长** → 自己 `realloc`，还得自己记容量，写漏一次就泄漏或越界。
- **传进函数就退化成指针** → `sizeof(a)` 拿到的是指针大小（第 9 周那个坑）。

`vector` 把这三件事收进一个对象。它解决的问题叫**「长度与数据的归属」**：长度和数据绑在一起，谁持有对象谁负责释放。

### 1.2 语法逐项拆

```cpp
#include <vector>

std::vector<int> v;
```

| 部分 | 角色 |
| --- | --- |
| `std` | 标准库的**命名空间** |
| `vector` | **模板名**，意思是「可变长数组」这类容器 |
| `<int>` | **模板参数**，告诉它装什么；装结构体就写 `<Node>` |
| `v` | 对象本身 |

### 1.3 内存视角

```
栈:  v ──┐         堆: [ 3 ][ 1 ][ 2 ][   ][   ]
         └──► start    end        cap_end
```

- 对象 `v` 本身在**栈上**，只占三个指针大小。
- 元素存在**堆上**，由 `v` 自己管，出作用域时自动释放。
- `size()` $=$ `end − start`；`capacity()` $=$ `cap_end − start`。

### 1.4 `push_back` 真实行为（实测）

每次 `push_back` 前后打印 `size` / `capacity` / 数据块地址：

| push 之后 | `size()` | `capacity()` | 数据块地址 |
| --- | --- | --- | --- |
| 0 | 1 | 1 | `0x7122c0` |
| 1 | 2 | 2 | `0x7122e0` ← **搬家** |
| 2 | 3 | 4 | `0x715d40` ← **搬家** |
| 3 | 4 | 4 | `0x715d40` |
| 4 | 5 | 8 | `0x719240` ← **搬家** |
| 5 | 6 | 8 | `0x719240` |
| 6 | 7 | 8 | `0x719240` |
| 7 | 8 | 8 | `0x719240` |
| 8 | 9 | 16 | `0x710300` ← **搬家** |

三处要盯：

1. `size` 每次加 1，`capacity` 隔几次才跳一次，跳法是 $1 \to 2 \to 4 \to 8 \to 16$ —— **每次翻倍**。
2. **`capacity` 一变，地址一定跟着变**：旧块被丢掉，数据搬到了新地方。
3. 不是每次 `push_back` 都搬家：8 次只搬了 4 次。

### 1.5 搬家那一刻

`size=2, capacity=2`，满了，再放一个：

```
第一步：另找一块大一号的（2 → 4）
  旧块: [ 3 ][ 1 ]            ← 待会儿丢掉
  新块: [ 3 ][ 1 ][ 2 ][   ]  ← 搬过来，再放新的

第二步：v 指向新块，旧块释放
  v ──► [ 3 ][ 1 ][ 2 ][   ]   size=3  capacity=4
```

**这就是地址为什么会变**：`v` 换了指向的地方。

### 1.6 回头看：你写过这套动作

```c
int *p = malloc(n * sizeof(int));
...
p = realloc(p, 2 * n * sizeof(int));
```

`push_back` 就是**把这句 `realloc` 藏在里面**，还帮你算好了新容量、搬好了数据、释放了旧块。它不是新东西，是你写过三遍的过程被包成了不用操心的东西。

### 1.7 唯一要记的坑

**搬家 = 旧地址作废。** 搬完旧内存已还给系统，手里还捏着旧地址就是野指针——**和第 9 周 `realloc` 之后的坑一模一样**。

### 1.8 常用操作

```cpp
std::vector<int> v;          // 空
v.push_back(x);              // 尾部追加
v.size();                    // 元素个数，size_t（无符号）
v[i];                        // 不查越界
v.at(i);                     // 查越界，抛异常，慢
v.pop_back();                // 删尾部
v.clear();                   // 清空
v.empty();                   // 是否为空
std::vector<int> w(n, 0);    // 直接建 n 个 0
```

## 2. `string`：不用再管 `'\0'`

C 的字符串是 `char` 数组 + 你自己保证有个 `'\0'`。`string` 把长度也记着：

```cpp
#include <string>

std::string s = "hello";
s.size();                  // 5
s[0];                      // 'h'
s += " world";             // 追加
s.substr(1, 3);            // "ell"
s.find("world");           // 下标；找不到返回 std::string::npos
s.c_str();                 // 转 const char *，传给 C 函数时用
```

- 长度自动管，**不用传 `n`**，也**不怕忘记写 `'\0'`**。
- `+=` 就能变长，不用 `strcat` + 容量计算。
- `s.size()` 和 `v.size()` 一样是 `size_t`，符号问题同 §1。

> [!warning] `getline` 的经典坑
> ```cpp
> int n;
> std::cin >> n;                 // 只读到数字，换行符留在缓冲里
> std::string line;
> std::getline(std::cin, line);  // 立刻读到那个残留换行 → 空串
> ```
> 中间补一句 `std::cin.ignore();`。

## 3. `sort`：一行替掉你手写的排序

```cpp
#include <algorithm>

std::sort(v.begin(), v.end());                        // 升序
std::sort(v.begin(), v.end(), std::greater<int>());   // 降序
```

时间复杂度 $O(n \log n)$，底层是内省排序（introsort）。你第 8 周手写过选择排序，是 $O(n^2)$——**数据量一万时是 1 亿次对 14 万次。**

### 自定义比较函数

`cmp(a, b)` 返回 `true` 表示 **`a` 应该排在 `b` 前面**：

```cpp
bool cmp(int a, int b) {
    return a > b;            // 降序
}
std::sort(v.begin(), v.end(), cmp);
```

**排序结构体是 `sort` 最常见的用法**，也是为什么必须先学结构体（第 11 周）：

```cpp
struct Student {
    std::string name;
    int score;
};

bool by_score(const Student &a, const Student &b) {
    if (a.score != b.score) return a.score > b.score;   // 分数高的在前
    return a.name < b.name;                             // 同分按名字升序
}
std::sort(v.begin(), v.end(), by_score);
```

> [!warning] `cmp` 必须满足「严格弱序」
> `a == b` 时必须返回 `false`。写成 `return a.score >= b.score;` 会让排序行为未定义——**可能死循环，可能结果错乱**。这就是为什么上面写成先判不等。

## 4. `map` / `set`：带查找的容器

```cpp
#include <map>
#include <set>

std::map<std::string, int> m;    // 键 → 值，按键升序
m["apple"] = 3;                  // 键不存在时自动建为 0，再赋值
m.count("apple");                // 1（存在）或 0
m.find("apple");                 // 迭代器，找不到为 m.end()

std::set<int> S;                 // 有序集合，自动去重
S.insert(3);
S.count(3);
```

- 每次操作 $O(\log n)$（底层红黑树）。
- **`map` 里 `m[key]` 会创建键**。只想查、不想建，用 `count()` 或 `find()`。
- 要 $O(1)$ 用 `unordered_map` / `unordered_set`——**C++11 才有，VC6 没有**。

## 5. `stack` / `queue` / `pair`

```cpp
#include <stack>
#include <queue>
#include <utility>

std::stack<int> st;              // 栈：后进先出
st.push(x); st.top(); st.pop(); st.empty(); st.size();

std::queue<int> q;               // 队列：先进先出
q.push(x); q.front(); q.pop(); q.empty(); q.size();

std::pair<int, int> p(1, 2);     // 两个值捆一起
p.first; p.second;
```

`std::priority_queue<int>` 是大顶堆：`top()` 取当前最大值，每次操作 $O(\log n)$。

**注意**：`pop()` **没有返回值**，取和删是两步——先 `top()` 再 `pop()`。

## 6. 常见误区

- **`cin >> x` 写成 `&x`**：见 [01](01_cpp_basics.md) §2。
- **`size()` 与 `int` 比较**：报 `comparison of integer expressions of different signedness`。写 `(int)v.size()`。
- **无符号减法下溢**：`v.size() - 1` 在 `v` 为空时不是 $-1$，而是 `SIZE_MAX`。先判 `!v.empty()`。
- **扩容后旧指针失效**：搬家了，`&v[0]` 是野指针。
- **`cmp` 用了 `>=`**：违反严格弱序，行为未定义。
- **`map` 里用 `[]` 查存在性**：会悄悄插入新键，把「不存在」变成「存在且为 0」。
- **`pop()` 当返回值用**：`int x = st.pop();` 编译不过（`pop` 返回 `void`）。

## 7. 回收检测

1. `v.size()` 与 `v.capacity()` 差在哪？为什么 `push_back` 一个元素后，`size()` 只加 1，而 `capacity()` 可能直接翻倍？
2. 标准为什么让 `size()` 返回**无符号**的 `size_t` 而不是 `int`？它想避免什么事故？（提示：另一面的事故写在 [03](03_bounds_and_overflow.md) §2）
3. `v.push_back(x)` 之后，你之前从 `&v[0]` 拿到的那根指针还能用吗？为什么？
4. 为什么 `cmp(a, b)` 在 `a == b` 时必须返回 `false`？写成 `>=` 会怎样？
