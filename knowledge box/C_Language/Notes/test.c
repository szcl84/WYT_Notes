#include <stdio.h>

int SumOfPrimes(int x)
{
    int n;
    int k;
    int sum = 0;
    for (n = 2; n < x; n++)
    {
        int is_prime = 1;
        for (k = 2; k < n; k++)
        {
            if (n % k == 0)
            {
                is_prime = 0;
                break;
            }
        }
        if (is_prime == 1)
        {
            sum += n;
        }
    }
    return sum;
}
int main(void)
{
    int num;
    if (scanf("%d", &num) != 1)
    {
        return 1;
    }
    printf("%d", SumOfPrimes(num));
    return 0;
}