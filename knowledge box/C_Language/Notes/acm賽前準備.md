# ACM 賽前準備：從 C 到 C++ 的入門綱要

> 本卷由散記整理而成。定位是**入門綱要**，非完整教材：每節只留「夠用」的規則、一個可編譯的例子、一個常見陷阱。
> 環境：g++ 16.1.0（MinGW-w64）。建議旗標：`g++ -std=c++17 -O2 -Wall -Wextra`。

**目錄**

1. 賽場上的三個問題
2. 引用與指標
3. 流式輸入輸出
4. 函數：形參、實參與 return
5. 自定義函數的設計
6. 遞歸、DFS 與記憶化搜索
7. STL 容器
8. STL 演算法
9. `#define` 的實戰應用
10. 賽前檢查清單

---

## 1. 賽場上的三個問題

任何一題，先問三件事：

1. **讀什麼**——輸入格式（單組？多組？直到 EOF？）
2. **算什麼**——資料範圍決定型別（`int` 夠不夠？要不要 `long long`？），範圍也決定演算法（$n \le 10^5$ 就不能 $O(n^2)$）
3. **印什麼**——輸出格式（換行、空格、保留小數、`Case #x:` 前綴）

時間感：一般時限 1 秒 ≈ **$10^8$ 次**簡單運算。看到 $n \le 10^5$，就該想到 $O(n \log n)$；看到 $n \le 20$，多半是搜尋或狀壓。

> 先寫對，再寫快。能過題的暴力，勝過寫不完的優化。

---

## 2. 引用與指標

### 2.1 指標（C 的舊識）

```cpp
int a = 10;
int* p = &a;     // p 存放 a 的位址
*p = 20;         // 透過位址改值
```

指標可以為空、可以移動、可以重新指向——彈性大，責任也大。

### 2.2 引用（C++ 的別名）

```cpp
int a = 10;
int& r = a;      // r 是 a 的另一個名字，不是新變數
r = 20;          // a 也變成 20
```

三條鐵律：

- 宣告時**必須**綁定，之後**不能**改綁
- 不存在「空引用」，故比指標安全
- 不佔額外儲存（概念上就是別名）

### 2.3 對照

| 比較項 | 指標 `T*` | 引用 `T&` |
|--------|-----------|-----------|
| 是否可為空 | 可（`nullptr`） | 不可 |
| 是否可改指向 | 可 | 不可 |
| 宣告是否需初始化 | 否 | 是 |
| 語法 | 需 `*`、`&`、`->` | 與普通變數相同 |
| 典型用途 | 動態記憶體、鏈表、可選參數 | 傳參、避免複製、回傳別名 |

### 2.4 為何競賽偏愛引用

傳參時引用**不複製**，又比指標少一層符號：

```cpp
void addOneByValue(int x) { ++x; }      // 改的是副本，無效
void addOneByRef(int& x)  { ++x; }      // 改的是本體
void addOneByPtr(int* p)  { ++*p; }     // 也可以，但要多寫 *
```

> 「引用和複製可以直接替代指標」——此話大體成立：**參數傳遞**用 `const T&` 或 `T&`，**回傳別名**用 `T&`。但真正需要「可為空、可換指向」時，指標仍不可取代。

---

## 3. 流式輸入輸出

### 3.1 基本形

```cpp
#include <iostream>
using namespace std;

int main() {
    int n;
    cin >> n;
    cout << n << '\n';      // 用 '\n'，別用 endl
    return 0;
}
```

`cin >>` 會自動跳過空白與換行、自動轉型別，不必寫格式符——這是它相對 `scanf` 最大的好處。

### 3.2 加速（幾乎必寫）

```cpp
ios::sync_with_stdio(false);
cin.tie(nullptr);
```

- `sync_with_stdio(false)`：解除 C 與 C++ 流的同步，速度可提升數倍
- `cin.tie(nullptr)`：取消 `cin` 前自動 flush `cout`

**代價**：加速後不可再混用 `scanf/printf`（輸出順序可能錯亂）。

### 3.3 何時仍用 scanf/printf

- 需要嚴格格式（`%5.2f`、`%02d`）且不想寫 `setprecision`
- 題目資料量極大且 `cin` 仍 TLE

其餘情況，`cin/cout` 足夠，且不易因格式符寫錯而 WA。

### 3.4 多組輸入

```cpp
int a, b;
while (cin >> a >> b) {         // 讀到 EOF 自動結束
    cout << a + b << '\n';
}
```

`cin >>` 在運算式中會回傳流本身，可轉為 `bool`；讀取失敗即為 `false`。

若題目先給組數：

```cpp
int T;
cin >> T;
while (T--) { /* ... */ }
```

### 3.5 getline 與殘留換行

`cin >>` 不消耗行尾換行，`getline` 會立刻讀到空字串：

```cpp
int n;
cin >> n;
cin.ignore();                   // 吃掉換行符
string line;
getline(cin, line);
```

讀**整行**（含空格）只能用 `getline`。

### 3.6 輸出格式

```cpp
#include <iomanip>
cout << fixed << setprecision(2) << 3.14159 << '\n';   // 3.14
```

`fixed` 一經設定便持續有效，之後所有浮點輸出都固定小數位。

---

## 4. 函數：形參、實參與 return

### 4.1 形參與實參

```cpp
int add(int a, int b) { return a + b; }   // a、b 是形參
int x = add(3, 5);                        // 3、5 是實參
```

- **形參**：函數定義中的變數，函數呼叫時才誕生
- **實參**：呼叫時傳入的值，按位置一一對應
- 預設為**值傳遞**：形參是實參的副本

### 4.2 要改本體，就傳引用

```cpp
void swapWrong(int a, int b) { int t = a; a = b; b = t; }   // 無效
void swapRight(int& a, int& b) { int t = a; a = b; b = t; } // 有效
```

此即上一節「引用可替代指標」的實用場景。

### 4.3 return 的三種用法

**一、回傳結果**

```cpp
long long square(long long x) { return x * x; }
```

**二、提前結束（early return）**——用來消滅深層嵌套：

```cpp
bool isPrime(int n) {
    if (n < 2) return false;                 // 先處理邊界
    for (int i = 2; i * i <= n; ++i)
        if (n % i == 0) return false;        // 一遇因數即退出
    return true;
}
```

若不用提前 return，就得寫成層層 `if-else`。**競賽程式碼的第一原則：讓主幹盡量平。**

**三、`void` 函數中的 `return;`**

```cpp
void dfs(int x) {
    if (x > 10) return;      // 提早收工
    dfs(x + 1);
}
```

### 4.4 陣列作參數

```cpp
void f(int a[], int n);          // a 實質退化为指標 int*
void g(vector<int>& v);          // 引用傳 vector，不複製
```

C 風格陣列當參數會**丟失長度**，故必須另傳 `n`。C++ 中建議直接傳 `vector<int>&`；只讀不改則用 `const vector<int>&`。

### 4.5 回傳引用的陷阱

```cpp
int& bad() {
    int x = 0;
    return x;        // x 在函數結束即死，回傳的是懸垂引用
}
```

回傳引用只可指向**生命期長於函數**的對象（全域變數、`static`、傳入的引用參數）。競賽中非必要不回傳引用。

---

## 5. 自定義函數的設計

散記所云「自定義函數需要：簡潔、遞歸、依題目設定」，可歸為四條：

1. **單一職責**——一個函數只做一件事。`check(mid)` 只判斷可行性，不含二分邏輯。
2. **命名即註解**——`isPrime`、`calcDist`、`canFinish`，看名知意，省下註解。
3. **參數少而明確**——超過五個參數，多半該封裝成 `struct` 或改用全域變數（競賽中全域變數是常態，不算罪過）。
4. **依題目設定**——函數的簽名由「題目要你算什麼」決定，而非由課本範例決定。

反例（把三件事塞進一函數）：

```cpp
void solve() {
    // 讀入 + 排序 + 輸出全部混在一起，難以除錯
}
```

正例：

```cpp
void readInput();
void solveOne();
void printAnswer();
```

拆開後，出錯時一眼便知問題在哪一段。

---

## 6. 遞歸、DFS 與記憶化搜索

### 6.1 遞歸三要素

1. **終止條件**（base case）——何時不再遞歸
2. **遞推關係**——大問題如何化為小問題
3. **向終止收斂**——每次呼叫必須更接近終點

```cpp
long long fact(int n) {
    if (n <= 1) return 1;        // 終止
    return n * fact(n - 1);      // 遞推
}
```

### 6.2 遞歸的代價

每次呼叫佔一格棧。深度約 $10^5$ 以上有**爆棧**風險；屆時改寫迴圈，或改用顯式 `stack`。

### 6.3 樸素遞歸的重複計算

```cpp
long long fib(int n) {
    if (n <= 1) return n;
    return fib(n - 1) + fib(n - 2);
}
```

`fib(40)` 已需數秒——同一子問題被反覆求解，複雜度 $O(2^n)$。

### 6.4 記憶化搜索（memo）

把算過的答案存起來，下次直接取：

```cpp
long long memo[100];
bool seen[100];

long long fibMemo(int n) {
    if (n <= 1) return n;
    if (seen[n]) return memo[n];         // 查表
    seen[n] = true;
    return memo[n] = fibMemo(n - 1) + fibMemo(n - 2);   // 存表
}
```

複雜度由 $O(2^n)$ 降為 $O(n)$。**記憶化 = 遞歸 + 表格**，本質是以空間換時間。

適用條件：**子問題重疊**（會被重複問到）。若不重疊（如普通全排列），記憶化無益。

### 6.5 DFS 框架

深度優先：一條路走到底，走不通再退回。

**網格連通塊**：

```cpp
const int dx[4] = {-1, 1, 0, 0};
const int dy[4] = {0, 0, -1, 1};

int n, m;
char grid[105][105];
bool vis[105][105];

void dfs(int x, int y) {
    vis[x][y] = true;
    for (int d = 0; d < 4; ++d) {
        int nx = x + dx[d], ny = y + dy[d];
        if (nx < 0 || nx >= n || ny < 0 || ny >= m) continue;   // 出界
        if (grid[nx][ny] == '#' || vis[nx][ny]) continue;       // 障礙或已訪
        dfs(nx, ny);
    }
}
```

四行 `dx/dy` 是通用寫法，八方向只需擴充成 8 組。

**全排列（回溯）**：

```cpp
int a[10], n;
bool used[10];

void perm(int depth) {
    if (depth == n) {                          // 終止：填滿
        for (int i = 0; i < n; ++i) cout << a[i] << ' ';
        cout << '\n';
        return;
    }
    for (int i = 1; i <= n; ++i) {
        if (used[i]) continue;
        used[i] = true;
        a[depth] = i;
        perm(depth + 1);
        used[i] = false;                       // 回溯：撤銷選擇
    }
}
```

**回溯的關鍵在最後那行撤銷**——忘了它，第二條分支便無路可走。

---

## 7. STL 容器

三個最常用：`vector`、`map`、`set`。其餘先記一句話即可。

### 7.1 vector（動態陣列）

```cpp
#include <vector>
using namespace std;

vector<int> v = {3, 1, 4, 1, 5};
v.push_back(9);              // 尾插
cout << v.size() << '\n';    // 6
cout << v[0] << '\n';        // 下標訪問，不檢查越界
for (int& x : v) x *= 2;     // 範圍 for，引用才能改本體

vector<int> a(10);              // 10 個 0
vector<int> b(10, -1);          // 10 個 -1
vector<vector<int>> g(n, vector<int>(m, 0));   // n 行 m 列二維表
```

**陷阱**：

- `v.size()` 是 `unsigned`，`v.size() - 1` 在空 vector 上會變成極大值
- 不要在範圍 for 中 `push_back`（迭代器失效）

### 7.2 pair

```cpp
pair<int, int> p = {3, 7};
cout << p.first << ' ' << p.second << '\n';
vector<pair<int, int>> ps = {{2, 9}, {1, 5}};
sort(ps.begin(), ps.end());      // 先比 first，相等再比 second
```

### 7.3 map（有序鍵值表）

```cpp
#include <map>
map<string, int> cnt;
cnt["apple"]++;                  // 不存在則插入 0，再加一

if (cnt.count("apple")) { /* 存在 */ }

auto it = cnt.find("pear");
if (it != cnt.end()) cout << it->second << '\n';

for (auto& [k, v] : cnt)         // C++17 結構化綁定
    cout << k << ' ' << v << '\n';
```

**頭號陷阱**：`cnt[x]` 在 `x` 不存在時會**插入** `x`。若只想查詢，用 `count()` 或 `find()`——否則 `map` 會越查越大。

複雜度：`map` 每次操作 $O(\log n)$。若只需計數且鍵是小整數，用陣列更快。

### 7.4 其餘容器一句話

```cpp
set<int> s;                      // 有序不重複集合，O(log n)
s.insert(3);
if (s.count(3)) { }
for (int x : s) cout << x << ' ';

queue<int> q;                    // 先進先出，BFS 用
q.push(1); q.front(); q.pop();

stack<int> st;                   // 後進先出
st.push(1); st.top(); st.pop();

priority_queue<int> pq;          // 大根堆
pq.push(3); pq.top(); pq.pop();
priority_queue<int, vector<int>, greater<int>> minHeap;   // 小根堆
```

### 7.5 迭代器與半開區間

STL 的範圍一律是 `[begin, end)`——**含頭不含尾**。

```cpp
sort(v.begin(), v.end());        // 正確
// sort(v.begin(), v.end() - 1); // 少排一個
```

`end()` 指向最後元素的下一個位置，不可解引用。

---

## 8. STL 演算法

### 8.1 sort

```cpp
#include <algorithm>
sort(v.begin(), v.end());                            // 升序
sort(v.begin(), v.end(), greater<int>());            // 降序
```

**自定義比較器**——回傳 `true` 表示「a 應排在 b 前面」：

```cpp
bool cmp(int a, int b) { return a > b; }             // 降序
sort(v.begin(), v.end(), cmp);
```

**必須是嚴格弱序**：不可寫 `a <= b`，否則相等元素互相比較會破壞排序，導致越界（RE）。

**lambda 寫法**（競賽常用，省一個函數）：

```cpp
sort(v.begin(), v.end(), [](int a, int b) { return a > b; });
```

**結構體排序**：

```cpp
struct Node { int id, score; };

bool cmpNode(const Node& a, const Node& b) {
    if (a.score != b.score) return a.score > b.score;   // 分高者先
    return a.id < b.id;                                 // 同分則編號小者先
}
sort(nodes.begin(), nodes.end(), cmpNode);
```

排序 $O(n \log n)$。**排序是競賽最便宜的預處理**：排完之後，二分、去重、貪心都變得容易。

### 8.2 reverse

```cpp
reverse(v.begin(), v.end());
reverse(a, a + n);              // C 陣列用指標
```

### 8.3 unique（去重）

```cpp
sort(v.begin(), v.end());                            // 前提：已排序
v.erase(unique(v.begin(), v.end()), v.end());
```

`unique` 只把重複元素移到尾端，**不會刪除**，故必須配合 `erase`。

### 8.4 lower_bound / upper_bound（二分）

```cpp
sort(v.begin(), v.end());
auto it = lower_bound(v.begin(), v.end(), 42);       // 第一個 >= 42
if (it != v.end()) cout << *it << '\n';
cout << it - v.begin() << '\n';                      // 轉成下標
```

- `lower_bound`：第一個 $\ge x$
- `upper_bound`：第一個 $> x$
- 前提同樣是**已排序**，$O(\log n)$

### 8.5 其他常用

```cpp
long long sum = accumulate(v.begin(), v.end(), 0LL);   // 注意 0LL
int mx = *max_element(v.begin(), v.end());
int mn = *min_element(v.begin(), v.end());
int c  = count(v.begin(), v.end(), 3);
```

`accumulate` 的初值寫 `0` 會以 `int` 累加而溢位，故寫 `0LL`。

---

## 9. `#define` 的實戰應用

### 9.1 常量

```cpp
#define MAXN 100005
#define INF  0x3f3f3f3f
```

`0x3f3f3f3f` 約 $10^9$，兩兩相加不溢位，是競賽慣用的「無窮大」。

現代寫法可改用 `const int MAXN = 100005;`——有型別檢查，除錯時也看得到值。

### 9.2 別名

```cpp
typedef long long ll;
using ll  = long long;               // 較新、可讀性更好
using pii = pair<int, int>;
```

### 9.3 簡寫宏（競賽特有的偷懶）

```cpp
#define all(x) (x).begin(), (x).end()
sort(all(v));                        // 等於 sort(v.begin(), v.end())

#define rep(i, a, b) for (int i = (a); i < (b); ++i)
rep(i, 0, n) cout << a[i] << ' ';
```

宏展開是**純文字替換**，參數務必加括號。

### 9.4 宏函數的陷阱

```cpp
#define SQR(x) x * x
SQR(1 + 2)        // 展開成 1 + 2 * 1 + 2 = 5，不是 9
```

正確寫法：

```cpp
#define SQR(x) ((x) * (x))
```

即便如此，`x` 若有副作用（如 `SQR(i++)`）仍會被求值兩次。**能用 `inline` 函數就不要用宏函數**。

### 9.5 `#define int long long` 之險

常見於競賽模板：

```cpp
#define int long long
signed main() { /* ... */ }
```

它能免去溢位之憂，代價是：

- `printf("%d", x)` 格式不符（`long long` 需 `%lld`）
- 記憶體與常數變大，可能 MLE 或變慢
- 與 STL 的 `int` 型別混用時語意混亂

**建議**：只在確認會溢位且圖省事時使用；平常用 `long long` 明確宣告。

### 9.6 何時不該用宏

- 能寫成 `const` / `constexpr` 的常量
- 能寫成 `inline` 函數的短邏輯
- 需要除錯的程式碼（宏在除錯器中不可見）

---

## 10. 賽前檢查清單

### 10.1 開賽前

- [ ] 編譯旗標：`-std=c++17 -O2 -Wall -Wextra`
- [ ] 模板開頭已寫 `ios::sync_with_stdio(false); cin.tie(nullptr);`
- [ ] 陣列大小比題目上限**多 5**（防差一越界）
- [ ] 確認資料範圍，該用 `long long` 就用

### 10.2 常見錯誤速查

| 症狀 | 常見原因 |
|------|----------|
| WA | `int` 溢位；邊界少一；0-index 與 1-index 混用；未初始化；`map` 用 `[]` 查詢改變了內容 |
| TLE | 用了 `endl`（每次 flush）；`cin` 未加速；複雜度估錯；死循環 |
| RE | 陣列越界；遞歸爆棧；除以零；對空容器取 `front()` / `top()` |
| CE | 少 `#include`；`sort` 比較器寫成 `<=`；用 C 的寫法編 C++ |

### 10.3 寫題節奏

1. 讀完題，先手算小例子
2. 估複雜度，對照資料範圍
3. 寫核心函數，先讓它跑通小測資
4. 再造大測資與邊界（$n=0$、$n=1$、全相同、極大值）
5. 卡住超過 20 分鐘，換題，回頭再戰

### 10.4 建議練習順序

| 階段 | 題型 | 對應本卷 |
|------|------|----------|
| 1 | A+B、多組輸入、直到 EOF | §3.4 |
| 2 | 排序 + 自定義比較器 | §8.1 |
| 3 | `map` 計數、去重 | §7.3、§8.3 |
| 4 | 全排列、連通塊 | §6.5 |
| 5 | 爬樓梯、數字三角形（記憶化） | §6.4 |
| 6 | 二分查找（`lower_bound`） | §8.4 |

---

## 附：最小可編譯模板

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    vector<int> a(n);
    for (int& x : a) cin >> x;

    sort(a.begin(), a.end());
    for (int x : a) cout << x << ' ';
    cout << '\n';
    return 0;
}
```

`<bits/stdc++.h>` 是 GCC 的「萬用標頭」，MinGW 與多數評測機皆支援；但非 C++ 標準，換編譯器（如 MSVC）會失敗。求穩妥，可改為逐一 `#include`。
