#include <stdio.h>
#include <string.h>
int main(void)
{
    char answer[6] = {'_', '_', '_', '_', '_', '\0'};
    int round = 0;
    char input;
    for (round = 1; round <= 6 && strcmp(answer, "ranni") != 0; round++)
    {
        printf("now,it is ROUND %d\n", round);
        printf("and you have %d chance(s) to try\n", 6 - round);

        if (scanf(" %c", &input) != 1)
        {
            break;
        }

        if (input == 'r')
        {
            answer[0] = 'r';
        }
        else if (input == 'a')
        {
            answer[1] = 'a';
        }
        else if (input == 'n')
        {
            answer[2] = 'n';
            answer[3] = 'n';
        }
        else if (input == 'i')
        {
            answer[4] = 'i';
        }
        else
        {
            printf("haha,it's wrong\n");
        }

        printf("%s\n", answer);
    }

    if (strcmp(answer, "ranni") == 0)
    {
        printf("ok,you win.it's really a bad day\n");
    }
    else
    {
        printf("you are a loser.hahaha,the answer is ranni\n");
    }
    int c;
    while ((c = getchar()) != '\n' && c != EOF)
    {
        ;
    }
    getchar();
    return 0;
}