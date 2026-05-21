
import pygame
import sys
import math
import random

# ==============================================================================
# КОНФИГУРАЦИЯ И НАСТРОЙКИ
# ==============================================================================
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

COLOR_SKY = (100, 149, 237)
COLOR_MOUNT_DARK = (44, 62, 80)
COLOR_MOUNT_LIGHT = (52, 73, 94)

ROAD_COLORS_A = {
    "grass": (34, 139, 34),
    "rumble": (255, 255, 255),
    "road": (45, 45, 45),
    "lane": (255, 255, 0)
}

ROAD_COLORS_B = {
    "grass": (46, 125, 50),
    "rumble": (211, 47, 47),
    "road": (55, 55, 55),
    "lane": (55, 55, 55)
}


# ==============================================================================
# СТРУКТУРА ДАННЫХ ДОРОГИ
# ==============================================================================
class Line:
    def __init__(self, index):
        self.index = index
        self.x = 0
        self.y = 0
        self.z = index * 200
        self.curve = 0
        self.screen_x = 0
        self.screen_y = 0
        self.screen_w = 0
        self.sprite_type = None
        self.sprite_offset = 0

    def project(self, player_x, player_y, player_z, camera_depth):
        world_x = self.x - player_x
        world_y = self.y - player_y
        world_z = self.z - player_z

        if world_z <= 0:
            return False

        scale = camera_depth / world_z
        self.screen_x = int((SCREEN_WIDTH / 2) + (scale * world_x * SCREEN_WIDTH / 2))
        self.screen_y = int((SCREEN_HEIGHT / 2) - (scale * world_y * SCREEN_HEIGHT / 2))
        self.screen_w = int(scale * 1500 * SCREEN_WIDTH / 2)
        return True


# ==============================================================================
# ГЛАВНЫЙ ИГРОВОЙ ДВИЖОК
# ==============================================================================
class RetroRacer:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Retro Pseudo-3D Racer (OutRun Style)")
        self.clock = pygame.time.Clock()

        self.camera_depth = 0.84
        self.horizon = SCREEN_HEIGHT // 2

        # Состояния игры: "PLAYING", "GAMEOVER"
        self.game_state = "PLAYING"
        self.reset_game()

    def reset_game(self):
        """Сброс всех параметров к началу гонки"""
        self.player_x = 0.0
        self.player_z = 0.0
        self.speed = 0.0
        self.max_speed = 250.0
        self.bg_offset = 0.0
        self.stage_progress = 0

        self.lines = []
        self.generate_track()
        self.game_state = "PLAYING"

    def generate_track(self):
        num_segments = 1500
        for i in range(num_segments):
            line = Line(i)

            # Повороты
            if 150 < i < 350:
                line.curve = 2.0
            elif 550 < i < 850:
                line.curve = -3.0
            elif i > 1000:
                line.curve = math.sin(i / 25.0) * 2.5

            # Холмы
            if 300 < i < 600:
                line.y = math.sin((i - 300) / 25.0) * 500

            # Препятствия на обочине
            if i % 6 == 0:
                line.sprite_offset = -1.8 if random.random() > 0.5 else 1.8
                line.sprite_type = "palm" if random.random() > 0.4 else "rock"

            self.lines.append(line)

        self.track_length = len(self.lines) * 200

    def update(self):
        if self.game_state != "PLAYING":
            return

        keys = pygame.key.get_pressed()

        # Улучшенный просчет газа и торможения
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.speed += 3.0
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.speed -= 6.0
        else:
            self.speed -= 2.0

        self.speed = max(0.0, min(self.speed, self.max_speed))
        self.player_z += self.speed

        # Проверка финиша
        if self.player_z >= self.track_length:
            self.player_z = 0

        current_segment_idx = int(self.player_z / 200) % len(self.lines)
        current_line = self.lines[current_segment_idx]

        # --- ИСПРАВЛЕННОЕ УПРАВЛЕНИЕ И ИНЕРЦИЯ ---
        if self.speed > 0:
            speed_ratio = (self.speed / self.max_speed)
            steer_power = 0.014 * (1.5 - speed_ratio)  

            # Исправлено: теперь корректно уменьшаем координату при рулении влево
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.player_x -= steer_power
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.player_x += steer_power

            # Честная инерция: компенсируем сдвиг дороги, чтобы машина 
            # оставалась на месте относительно экрана, если игрок не рулит
            self.player_x -= current_line.curve * 0.0072 * speed_ratio

        # Параллакс задника
        self.bg_offset += current_line.curve * (self.speed / self.max_speed) * 0.6

        # --- ПРОВЕРКА ВЫЛЕТА С ТРАССЫ ---
        # 1.15 - внешняя граница поребрика.
        if abs(self.player_x) > 1.15 and self.speed > 20:
            self.game_state = "GAMEOVER"
            self.speed = 0.0  

    def handle_input(self):
        """Отдельная обработка кликов для меню проигрыша"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if self.game_state == "GAMEOVER" and event.key == pygame.K_SPACE:
                    self.reset_game()

    def draw(self):
        self.screen.fill(COLOR_SKY)
        self.draw_mountains()

        start_position = int(self.player_z / 200)
        cam_height = 1500 + self.lines[start_position % len(self.lines)].y
        max_y = SCREEN_HEIGHT

        x_modifier = 0.0
        dx = 0.0

        # Отрисовка сканлайнов дороги
        for i in range(start_position, start_position + 160):
            line = self.lines[i % len(self.lines)]
            dx += x_modifier
            x_modifier += line.curve
            line.x = dx

            z_offset = self.track_length if i >= len(self.lines) else 0
            success = line.project(self.player_x * 1500 - dx, cam_height, self.player_z - z_offset, self.camera_depth)

            if not success or line.screen_y >= max_y or line.screen_y < self.horizon:
                continue

            max_y = line.screen_y
            colors = ROAD_COLORS_A if (i // 3) % 2 == 0 else ROAD_COLORS_B
            prev_line = self.lines[(i - 1) % len(self.lines)]

            if i > start_position:
                # Трава
                pygame.draw.rect(self.screen, colors["grass"],
                                 (0, line.screen_y, SCREEN_WIDTH, prev_line.screen_y - line.screen_y))
                # Обочина
                self.draw_sub_segment(prev_line.screen_x, prev_line.screen_y, prev_line.screen_w * 1.15,
                                      line.screen_x, line.screen_y, line.screen_w * 1.15, colors["rumble"])
                # Асфальт
                self.draw_sub_segment(prev_line.screen_x, prev_line.screen_y, prev_line.screen_w,
                                      line.screen_x, line.screen_y, line.screen_w, colors["road"])
                # Разделительная линия
                self.draw_sub_segment(prev_line.screen_x, prev_line.screen_y, prev_line.screen_w * 0.02,
                                      line.screen_x, line.screen_y, line.screen_w * 0.02, colors["lane"])

        # Отрисовка придорожного окружения
        for i in range(start_position + 140, start_position, -1):
            line = self.lines[i % len(self.lines)]
            if line.sprite_type:
                self.draw_sprite(line)

        # Отрисовка игрока или экрана аварии
        if self.game_state == "PLAYING":
            self.draw_player()
        elif self.game_state == "GAMEOVER":
            self.draw_gameover_screen()

        self.draw_hud()
        pygame.display.flip()

    def draw_sub_segment(self, x1, y1, w1, x2, y2, w2, color):
        pygame.draw.polygon(self.screen, color, [(x1 - w1, y1), (x1 + w1, y1), (x2 + w2, y2), (x2 - w2, y2)])

    def draw_mountains(self):
        offset = int(self.bg_offset) % SCREEN_WIDTH
        for i in range(-1, 2):
            x_pos = i * SCREEN_WIDTH - offset
            pygame.draw.polygon(self.screen, COLOR_MOUNT_DARK,
                                [(x_pos, self.horizon), (x_pos + 200, self.horizon - 120), (x_pos + 400, self.horizon)])
            pygame.draw.polygon(self.screen, COLOR_MOUNT_LIGHT,
                                [(x_pos + 200, self.horizon), (x_pos + 450, self.horizon - 80),
                                 (x_pos + 700, self.horizon)])
        pygame.draw.rect(self.screen, (34, 139, 34), (0, self.horizon, SCREEN_WIDTH, SCREEN_HEIGHT - self.horizon))

    def draw_sprite(self, line):
        sprite_x = line.screen_x + int(line.screen_w * line.sprite_offset)
        sprite_y = line.screen_y
        sprite_size = int(line.screen_w * 0.35)
        if sprite_size <= 0: return

        if line.sprite_type == "palm":
            pygame.draw.rect(self.screen, (139, 69, 19),
                             (sprite_x - sprite_size // 10, sprite_y - sprite_size, sprite_size // 5, sprite_size))
            pygame.draw.circle(self.screen, (46, 139, 87), (sprite_x, sprite_y - sprite_size), sprite_size // 3)
        else:
            pygame.draw.ellipse(self.screen, (120, 120, 120),
                                (sprite_x - sprite_size // 2, sprite_y - sprite_size // 3, sprite_size,
                                 sprite_size // 3))

    def draw_player(self):
        car_w = 160
        car_h = 65
        car_x = SCREEN_WIDTH // 2 - car_w // 2
        car_y = SCREEN_HEIGHT - 110

        keys = pygame.key.get_pressed()
        steer_shift = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: steer_shift = -10
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: steer_shift = 10

        pygame.draw.rect(self.screen, (231, 76, 60), (car_x + steer_shift, car_y, car_w, car_h), border_radius=8)
        pygame.draw.rect(self.screen, (41, 128, 185), (car_x + 30 + steer_shift, car_y - 20, car_w - 60, 25),
                         border_radius=4)
        pygame.draw.rect(self.screen, (192, 41, 43), (car_x + steer_shift, car_y + 10, 20, 15))
        pygame.draw.rect(self.screen, (192, 41, 43), (car_x + car_w - 20 + steer_shift, car_y + 10, 20, 15))
        pygame.draw.rect(self.screen, (10, 10, 10), (car_x - 8 + steer_shift, car_y + 15, 12, 40), border_radius=3)
        pygame.draw.rect(self.screen, (10, 10, 10), (car_x + car_w - 4 + steer_shift, car_y + 15, 12, 40),
                         border_radius=3)

    def draw_gameover_screen(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        font_big = pygame.font.SysFont("Courier New", 42, bold=True)
        font_sub = pygame.font.SysFont("Courier New", 20, bold=True)

        text1 = font_big.render("ВЫ ВЫЛЕТЕЛИ С ТРАССЫ!", True, (231, 76, 60))
        text2 = font_sub.render("Жми ПРОБЕЛ для перезапуска гонки", True, (255, 255, 255))

        self.screen.blit(text1, (SCREEN_WIDTH // 2 - text1.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
        self.screen.blit(text2, (SCREEN_WIDTH // 2 - text2.get_width() // 2, SCREEN_HEIGHT // 2 + 20))

    def draw_hud(self):
        font = pygame.font.SysFont("Courier New", 24, bold=True)
        speed_kmh = int((self.speed / self.max_speed) * 240) if self.game_state == "PLAYING" else 0

        speed_text = font.render(f"SPEED: {speed_kmh:03d} KM/H", True, (255, 255, 255))
        self.screen.blit(speed_text, (30, 30))

        progress = int((self.player_z / self.track_length) * 100)
        pos_text = font.render(f"PROGRESS: {progress}%", True, (255, 255, 0))
        self.screen.blit(pos_text, (30, 65))

    def run(self):
        while True:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    game = RetroRacer()
    game.run()
