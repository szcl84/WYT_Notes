#include <stdio.h>
int counting_and_rest_and_totalize(int month, int pay[], int rest[])
{
    int for_true = 0;

    for (month = 0; month <= 11; month++)
    {
        while (rest[month] >= 100)
        {
            rest[month] -= 100;
            for_true++;
        }
        rest[month + 1] = 300 - pay[month] + rest[month];
    }

    return rest[11] + 120 * for_true;
}
