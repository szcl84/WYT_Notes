// 我認爲傻逼不配下井字棋所以沒有寫因爲下重，下錯而產生問題，需要修復的函數
#include <stdio.h>
void print_board(char arr[][3], int a);
void players_turn(char arr[][3], int n, int a, int b, int r);
int check_win(char arr[][3], int a);
int main(void)
{
    int row = 0, column = 0;
    int round = 0;
    char arr[3][3] = {{' ', ' ', ' '}, {' ', ' ', ' '}, {' ', ' ', ' '}};
    for (; check_win(arr, 2) && round <= 8; round++)
    {
        print_board(arr, 2);
        scanf("%d %d", &row, &column);
        players_turn(arr, 2, row, column, round);
    }
    if (round % 2 == 0)
    {
        printf("player2's win");
    }
    else if (round == 9)
    {
        printf("no winner");
    }
    else
    {
        printf("player1's win");
    }
    return 0;
}
void print_board(char arr[3][3], int a)
{
    for (int row = 0; row <= 2; row++)
    {
        for (int column = 0; column <= 2; column++)
        {
            printf("%c|", arr[row][column]);
        }
        printf("\n------\n");
    }
}
void players_turn(char arr[3][3], int n, int a, int b, int r)
{
    if (r % 2 == 0)
    {
        printf("player1\n");
        arr[a][b] = 'O';
    }
    else
    {
        printf("player2\n");
        arr[a][b] = 'X';
    }
}
int check_win(char arr[3][3], int a)
{
    int check = 1;
    for (int row = 0; row <= 2; row++)
    {
        if (arr[row][0] == arr[row][1] && arr[row][1] == arr[row][2] && arr[row][0] != ' ')
        {
            check = 0;
        }
    }
    for (int column = 0; column <= 2; column++)
    {
        if (arr[0][column] == arr[1][column] && arr[1][column] == arr[2][column] && arr[1][column] != ' ')
        {
            check = 0;
        }
    }
    if (arr[0][0] == arr[1][1] && arr[1][1] == arr[2][2] && arr[0][0] != ' ')
    {
        check = 0;
    }
    if (arr[0][2] == arr[1][1] && arr[1][1] == arr[2][0] && arr[1][1] != ' ')
    {
        check = 0;
    }
    if (check == 0)
        print_board(arr, 2);
    return check;
}
