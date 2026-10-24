#include <stdio.h>

int main(void)
{
    int n = 0, m = 0, hx = 0, hy = 0;
    scanf("%d %d %d %d", &n, &m, &hx, &hy);

    long long dp[25][25] = {{0}};
    int blocked[25][25] = {{0}};

    int dx[9] = {0, -2, -1, 1, 2, 2, 1, -1, -2};
    int dy[9] = {0, 1, 2, 2, 1, -1, -2, -2, -1};

    for (int k = 0; k < 9; k++)
    {
        int x = hx + dx[k];
        int y = hy + dy[k];

        if (x < 0 || x > n || y < 0 || y > m)
        {
            continue; /* 棋盘之外，弃之 */
        }

        blocked[x][y] = 1;
    }

    for (int i = 0; i <= n; i++)
    {
        for (int j = 0; j <= m; j++)
        {
            if (blocked[i][j])
            {
                continue; /* dp 保持 0 */
            }
            if (i == 0 && j == 0)
            {
                dp[i][j] = 1;
                continue;
            }
            dp[i][j] = 0;
            if (i > 0)
            {
                dp[i][j] += dp[i - 1][j];
            }
            if (j > 0)
            {
                dp[i][j] += dp[i][j - 1];
            }
        }
    }

    printf("%lld\n", dp[n][m]);
    return 0;
}