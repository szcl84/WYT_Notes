#include <stdio.h>
int main(void)
{
    printf("Input n:");
    long long num = 0;
    if (scanf("%d", &num) != 1)
    {
        return 1;
    }
    int n = 1;
    int con = 0;
    do
    {
        num += n;
        n++;
        con = (n < num);
    } while (con);
    printf("sum = %d\n", num);
    return 0;
}