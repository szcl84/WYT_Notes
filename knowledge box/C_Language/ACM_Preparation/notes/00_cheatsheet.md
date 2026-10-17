# 00 速查

> 查得到的表格，不放推导。用法：练习时开着这一页，不必背。

## 一、C → C++ 差异（最容易踩的六处）

| 项目 | C（第 1~10 周） | C++ |
| --- | --- | --- |
| 头文件 | `#include <stdio.h>` | `#include <iostream>`；容器各自 include |
| 输入 | `scanf("%d", &n)` | `std::cin >> n` —— **不写 `&`** |
| 输出 | `printf("%d\n", n)` | `std::cout << n << "\n"` |
| 换行 | `"\n"` 即可 | `std::endl` 会**强制刷新缓冲**，比 `"\n"` 慢；竞赛用 `"\n"` |
| 字符串 | `char s[100]` + `strlen` | `std::string s` + `s.size()` |
| 数组 | `int a[100]`，长度自己记 | `std::vector<int> a`，自己记得长度 |

`cin` / `cout` 默认比 `scanf` / `printf` 慢。数据量大时在 `main` 开头加：

```cpp
std::ios::sync_with_stdio(false);
std::cin.tie(0);
```

## 二、六件套 API

### `vector` —— `#include <vector>`

```cpp
std::vector<int> v;          // 空
v.push_back(x);              // 尾部追加，满则自动扩容
v.size();                    // 元素个数，返回 size_t（无符号）
v[i];                        // 下标访问，不查越界
v.at(i);                     // 查越界，越界抛异常，慢
v.clear();                   // 清空
v.pop_back();                // 删除尾部
v.empty();                   // 是否为空
v.resize(n);                 // 改大小，新元素补 0
std::vector<int> w(n, 0);    // 直接建 n 个 0
```

### `string` —— `#include <string>`

```cpp
std::string s;
std::cin >> s;               // 读到空白为止
s.size();                    // 长度，size_t
s[i];                        // 单字符
s += "abc";                  // 追加
s.substr(pos, len);          // 子串
s.find("ab");                // 找不到返回 std::string::npos
s.c_str();                   // 转 const char *（传给 C 函数）
std::getline(std::cin, s);   // 读整行（含空格）
```

### `sort` —— `#include <algorithm>`

```cpp
std::sort(v.begin(), v.end());                        // 升序
std::sort(v.begin(), v.end(), std::greater<int>());   // 降序
```

自定义比较函数（`a` 排在 `b` 前面时返回 `true`）：

```cpp
bool cmp(int a, int b) {
    return a > b;            // 降序
}
std::sort(v.begin(), v.end(), cmp);
```

### `map` / `set` —— `#include <map>` / `<set>`

```cpp
std::map<std::string, int> m;   // 有序，按键升序
m["key"] = 1;                   // 键不存在时自动建为 0，再赋值
m.count("key");                 // 是否存在（0 或 1）
m.find("key");                  // 迭代器，找不到为 m.end()
m.size();

std::set<int> S;                // 有序集合，自动去重
S.insert(3);
S.count(3);
S.erase(3);
```

`map` / `set` 每次操作 $O(\log n)$。要 $O(1)$ 用 `unordered_map` / `unordered_set`（C++11 才有，VC6 没有）。

### `stack` / `queue` / `pair` —— `#include <stack>` / `<queue>` / `<utility>`

```cpp
std::stack<int> st;
st.push(x); st.top(); st.pop(); st.empty(); st.size();

std::queue<int> q;
q.push(x); q.front(); q.pop(); q.empty(); q.size();

std::pair<int, int> p(1, 2);
p.first; p.second;
```

`std::priority_queue<int>` 是大顶堆：`top()` 取当前最大值。

## 三、写完每道题的七问

1. **下标类型对上了吗？** `v.size()` 是无符号。写 `(int)v.size()`，或把 `i` 声明成 `size_t`。
2. **无符号减法会下溢吗？** `size_t` 相减前先判大小，或先判 `!v.empty()`。
3. **循环上界是 `< n` 还是 `<= n`？** 长度为 `n` 的数组，合法下标是 `0 .. n-1`。
4. **两数相乘会溢出吗？** `int` 上限约 $2.1 \times 10^9$；`i * i` 在 `i > 46340` 后溢出成负数。
5. **累加和用什么类型装？** `long long` 上限约 $9.2 \times 10^{18}$；乘之前确保操作数已提升。
6. **除法是整数除法还是浮点除法？** 要小数先转：`(double)a / b`。
7. **输出格式对上了吗？** 末尾一个 `"\n"` 就够；多打的空行不会被忽略。

> [!warning] 第 4、5 条是同一类病
> 名字都叫**「算到一半，类型装不下了」**。检查办法只有一种：**在纸上把最坏情况的具体数字代进去算一遍**。

## 四、输入细节

- `cin >> x` 的返回值可当布尔用：`if (!(std::cin >> n)) return 0;`
- `cin >> x` 会**跳过空白**，所以 `int` 不需要 C 里那套 `" %c"` 花招。
- `cin >> s`（`string`）读到空白为止；要读含空格的整行用 `std::getline(std::cin, s)`。
- `getline` 紧跟 `cin >> n` 之后会读到残留的换行，得到一个空串。中间补 `std::cin.ignore();`。
- 读入个数未知时用 `while (std::cin >> x) { ... }`，靠流状态结束循环。
