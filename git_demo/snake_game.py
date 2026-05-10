#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
贪吃蛇小游戏 — 纯终端版本
=========================
功能：
  - 键盘方向键 / WASD 控制蛇的移动
  - 吃食物（★）增加长度和分数
  - 撞墙或撞自身游戏结束
  - 游戏速度随分数增加逐渐加快

运行方式（在终端中执行）：
    python snake_game.py

依赖：仅使用 Python 标准库，无需额外安装
适用平台：Windows（使用 msvcrt 处理键盘输入）
"""

import os
import sys
import time
import random
import msvcrt
from enum import Enum
from collections import namedtuple
from typing import List, Optional


# ============================================================
#  常量 & 枚举
# ============================================================

class Direction(Enum):
    """方向枚举，值为 (x 增量, y 增量)"""
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


# 使用具名元组表示坐标点，相比普通元组可读性更好
Point = namedtuple('Point', ['x', 'y'])


# ============================================================
#  蛇 类
# ============================================================

class Snake:
    """管理蛇的状态：身体坐标、方向、移动与碰撞检测"""

    def __init__(self, start_point: Point, length: int = 3):
        """
        初始化蛇，默认水平向右放置

        :param start_point: 蛇头起始坐标
        :param length: 初始长度（含蛇头）
        """
        # 蛇身坐标列表，索引 0 为蛇头
        self.body: List[Point] = [
            Point(start_point.x - i, start_point.y)
            for i in range(length)
        ]
        self.direction: Direction = Direction.RIGHT

    # ---- 属性 ----

    @property
    def head(self) -> Point:
        """当前蛇头坐标"""
        return self.body[0]

    # ---- 方向控制 ----

    def change_direction(self, new_direction: Direction) -> None:
        """
        改变移动方向。禁止 180° 掉头（不能直接反向），
        因为反向意味着蛇头直接撞到身体第二节。

        :param new_direction: 期望的新方向
        """
        # 当前方向与期望方向互为相反数 → 忽略
        if (self.direction.value[0] + new_direction.value[0] == 0 and
                self.direction.value[1] + new_direction.value[1] == 0):
            return
        self.direction = new_direction

    # ---- 移动逻辑 ----

    def peek_next_head(self) -> Point:
        """计算下一步蛇头将要到达的位置（不实际移动）"""
        return Point(
            self.head.x + self.direction.value[0],
            self.head.y + self.direction.value[1]
        )

    def move(self, grow: bool = False) -> None:
        """
        执行一步移动：
          1. 将新蛇头插入 body 头部
          2. 如果未吃到食物（grow=False），移除尾部保持长度不变；
             如果吃到食物（grow=True），保留尾部使长度 +1

        :param grow: 是否增长（吃到食物时传 True）
        """
        new_head = self.peek_next_head()
        self.body.insert(0, new_head)
        if not grow:
            self.body.pop()  # 没吃到食物，尾部前移

    # ---- 碰撞检测 ----

    def check_self_collision(self) -> bool:
        """蛇头是否撞到自己的身体（不含蛇头自身）"""
        return self.head in self.body[1:]


# ============================================================
#  食物 类
# ============================================================

class Food:
    """食物管理：生成与位置"""

    def __init__(self, position: Point):
        self.position: Point = position

    @staticmethod
    def generate(snake_body: List[Point], width: int, height: int) -> Point:
        """
        在游戏区域内随机找一个未被蛇占据的位置作为新食物坐标。

        :param snake_body: 当前蛇的全部身体坐标
        :param width: 游戏区域宽度
        :param height: 游戏区域高度
        :return: 新食物坐标
        """
        while True:
            pos = Point(
                random.randint(1, width - 2),
                random.randint(1, height - 2)
            )
            if pos not in snake_body:
                return pos


# ============================================================
#  游戏主类
# ============================================================

class SnakeGame:
    """游戏主控：初始化、渲染、输入处理、状态更新、主循环"""

    # ---- 显示用字符（可在此处修改主题） ----
    WALL = '█'
    SNAKE_HEAD = '●'
    SNAKE_BODY = '○'
    FOOD = '★'
    EMPTY = ' '

    def __init__(self, width: int = 30, height: int = 20):
        """
        :param width: 游戏区域宽度（含墙的列数）
        :param height: 游戏区域高度（含墙的行数）
        """
        self.width = width
        self.height = height
        self.score: int = 0
        self.game_over: bool = False
        self.paused: bool = False

        # 蛇 —— 从区域中心开始
        start = Point(width // 2, height // 2)
        self.snake = Snake(start)

        # 食物
        self.food = Food(Food.generate(self.snake.body, width, height))

        # 初始移动间隔（秒），随得分递增会逐渐减小
        self.speed: float = 0.15

    # =========================================================
    #  渲染
    # =========================================================

    def _build_grid(self) -> List[List[str]]:
        """构建当前帧的二维字符网格"""
        # 全部初始化为空格
        grid = [[self.EMPTY for _ in range(self.width)] for _ in range(self.height)]

        # ---- 墙壁 ----
        for x in range(self.width):
            grid[0][x] = self.WALL
            grid[self.height - 1][x] = self.WALL
        for y in range(self.height):
            grid[y][0] = self.WALL
            grid[y][self.width - 1] = self.WALL

        # ---- 食物 ----
        grid[self.food.position.y][self.food.position.x] = self.FOOD

        # ---- 蛇身 ----
        for i, p in enumerate(self.snake.body):
            grid[p.y][p.x] = self.SNAKE_HEAD if i == 0 else self.SNAKE_BODY

        return grid

    def _render(self) -> None:
        """将当前游戏状态绘制到终端"""
        os.system('cls' if os.name == 'nt' else 'clear')

        grid = self._build_grid()

        # 标题栏
        print('═' * (self.width + 2))
        print(f'  贪吃蛇  │  得分: {self.score}  ')
        print('═' * (self.width + 2))

        # 游戏区域（字符间加空格使视觉比例更接近正方形）
        for row in grid:
            print(' '.join(row))

        # 底部操作提示
        print('═' * (self.width + 2))
        print('  W/↑:上  S/↓:下  A/←:左  D/→:右')
        print('  P:暂停  Q:退出')

        if self.paused:
            print(f'{"  游 戏 暂 停  ".center(self.width * 2, "═")}')

    def _render_game_over(self) -> None:
        """游戏结束画面"""
        os.system('cls' if os.name == 'nt' else 'clear')
        border = '=' * 40
        print(f'\n{border}')
        print(f'{"游 戏 结 束":^40}')
        print(border)
        print(f'{"最终得分: " + str(self.score):^40}')
        print(f'{border}\n')
        print('按任意键退出...')
        msvcrt.getch()  # 阻塞等待按键

    @staticmethod
    def _show_welcome() -> None:
        """显示欢迎画面"""
        border = '=' * 40
        print(f'\n{border}')
        print(f'{"贪  吃  蛇":^40}')
        print(border)
        print()
        print('  操作说明:')
        print('    W / ↑    向上移动')
        print('    S / ↓    向下移动')
        print('    A / ←    向左移动')
        print('    D / →    向右移动')
        print('    P        暂停 / 继续')
        print('    Q        退出游戏')
        print()
        print('  按任意键开始游戏...')
        msvcrt.getch()  # 阻塞等待按键

    # =========================================================
    #  输入处理
    # =========================================================

    def _handle_input(self) -> None:
        """检查键盘缓冲区，若有按键则处理"""
        if not msvcrt.kbhit():
            return

        key = msvcrt.getch()

        # ---- 方向键（首字节为 0xE0 的特殊序列） ----
        if key == b'\xe0':
            arrow = msvcrt.getch()
            mapping = {
                b'H': Direction.UP,
                b'P': Direction.DOWN,
                b'K': Direction.LEFT,
                b'M': Direction.RIGHT,
            }
            if arrow in mapping:
                self.snake.change_direction(mapping[arrow])

        # ---- 普通按键 ----
        else:
            try:
                char = key.decode('utf-8').lower()
            except UnicodeDecodeError:
                return

            key_map = {
                'w': Direction.UP,
                's': Direction.DOWN,
                'a': Direction.LEFT,
                'd': Direction.RIGHT,
            }
            if char in key_map:
                self.snake.change_direction(key_map[char])
            elif char == 'p':
                self.paused = not self.paused
            elif char == 'q':
                self.game_over = True

    # =========================================================
    #  游戏逻辑更新
    # =========================================================

    def _update(self) -> None:
        """更新一帧的游戏状态"""
        if self.paused or self.game_over:
            return

        # 1) 计算下一步蛇头位置
        next_head = self.snake.peek_next_head()

        # 2) 撞墙检测（墙壁占据第 0 / 最后一 行/列）
        if (next_head.x <= 0 or next_head.x >= self.width - 1 or
                next_head.y <= 0 or next_head.y >= self.height - 1):
            self.game_over = True
            return

        # 3) 判断是否吃到食物
        ate = (next_head == self.food.position)

        # 4) 执行移动（吃到食物则增长）
        self.snake.move(grow=ate)

        # 5) 撞自身检测（移动后蛇头可能在身体中）
        if self.snake.check_self_collision():
            self.game_over = True
            return

        # 6) 食物处理
        if ate:
            self.score += 10
            self.food.position = Food.generate(
                self.snake.body, self.width, self.height
            )
            # 随分数增加略微提速，最低间隔 0.05 秒
            self.speed = max(0.05, self.speed - 0.002)

    # =========================================================
    #  主循环
    # =========================================================

    def run(self) -> None:
        """游戏主循环：渲染 → 输入 → 更新 → 等待"""
        self._show_welcome()

        while not self.game_over:
            self._render()
            self._handle_input()
            self._update()
            time.sleep(self.speed)

        self._render_game_over()


# ============================================================
#  程序入口
# ============================================================

def main() -> None:
    """程序入口函数"""
    try:
        game = SnakeGame()
        game.run()
    except KeyboardInterrupt:
        # Ctrl+C 优雅退出
        sys.exit(0)


if __name__ == '__main__':
    main()
