#include <stdio.h>
#include <string.h>

int main(void)
{
    int count = 0;
    char name[20];
    int point = 0;
    int times = 0;
    int sum = 0;
    int highest_point = -1;
    int lowest_point = 101;
    char highest_name[20] = "";
    char lowest_name[20] = "";

    scanf("%d", &count);

    for (times = 1; times <= count; times++)
    {
        if (scanf("%19s %d", name, &point) != 2)
        {
            break;
        }

        sum += point;

        if (point > highest_point)
        {
            highest_point = point;
            strcpy(highest_name, name);
        }

        if (point < lowest_point)
        {
            lowest_point = point;
            strcpy(lowest_name, name);
        }
    }

    printf("count    = %d\n", count);
    printf("average  = %.2f\n", (double)sum / count);
    printf("highest  = %s %d\n", highest_name, highest_point);
    printf("lowest   = %s %d\n", lowest_name, lowest_point);

    return 0;
}