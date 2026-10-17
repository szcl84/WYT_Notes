// P01 求和与统计
//
// 题目
//   第一行一个整数 n，1 <= n <= 100000。
//   第二行 n 个整数 a[i]，-1000000000 <= a[i] <= 1000000000。
//   输出三行：
//     1) 这 n 个数的和
//     2) 最大值
//     3) 严格大于平均值的元素个数
//
// 约束
//   - 只用 <iostream> 与 <vector>，不用 <bits/stdc++.h>
//   - 不用 auto、不用范围 for、不用花括号初始化
//   - 循环下标与 a.size() 比较时不得产生符号警告
//   - 动手之前先回答：和用什么类型装？为什么？
//
// 编译（在 ACM_Preparation 目录下）
//   g++ -std=c++98 -pedantic-errors -Wno-long-long -Wall -Wextra
//       practice/P01_VectorSum.cpp -o output/P01.exe
//
// 讲解见 ../notes/01_cpp_basics.md、../notes/02_stl_containers.md、
// ../notes/03_bounds_and_overflow.md

#include <iostream>
#include <vector>

int main(void) {
    int n = 0;
    if (!(std::cin >> n)) {
        return 1;
    }

    std::vector<int> a;
    for (int i = 0; i < n; i++) {
        int x = 0;
        std::cin >> x;
        a.push_back(x);
    }

    // 〘待补〙1. 求和并输出

    // 〘待补〙2. 输出最大值

    // 〘待补〙3. 输出严格大于平均值的元素个数

    return 0;
}
