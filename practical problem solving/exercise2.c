#include <stdio.h>

int counting_number(int total, int amount, int price)
{
    if (amount <= 0)
    {
        return 0;
    }
    int n = 0;
    while (n * amount < total)
    {
        n++;
    }
    return n * price;
}

void check_smaller(int a, int b, int c)
{
    int min = a;
    if (b < min)
    {
        min = b;
    }
    if (c < min)
    {
        min = c;
    }
    printf("%d\n", min);
}

int main(void)
{
    int total = 0;
    int an = 0, ap = 0;
    int bn = 0, bp = 0;
    int cn = 0, cp = 0;

    if (scanf("%d", &total) != 1)
    {
        return 1;
    }
    if (scanf("%d %d", &an, &ap) != 2)
    {
        return 1;
    }
    if (scanf("%d %d", &bn, &bp) != 2)
    {
        return 1;
    }
    if (scanf("%d %d", &cn, &cp) != 2)
    {
        return 1;
    }

    int ca = counting_number(total, an, ap);
    int cb = counting_number(total, bn, bp);
    int cc = counting_number(total, cn, cp);
    check_smaller(ca, cb, cc);
    return 0;
}