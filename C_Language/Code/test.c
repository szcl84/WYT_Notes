#include <stdio.h>
int main()
{
    int num = 0;
    scanf("%d", &num);
    if (num > 0)
    {
        printf("p");
    }
    else if (num == 0)
    {
        printf("z");
    }
    else if (num < 0)
    {
        printf("m");
    }
    return 0;
}