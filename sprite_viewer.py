"""
Тулза для просмотра спрайтов пака Tiny Dungeon.
Показывает все тайлы сеткой с номерами.
Кликни по спрайту — в консоль выведется его имя файла.
"""
import pygame
import os
import sys

# Путь к папке Tiles относительно этого файла
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TILES_DIR = os.path.join(BASE_DIR, "assets", "tiny-dungeon", "Tiles")

SCALE = 3  # увеличение спрайта (16 * 3 = 48px)
COLS = 14  # спрайтов в ряду
CELL = 64  # размер ячейки сетки


def main():
    pygame.init()

    if not os.path.exists(TILES_DIR):
        print(f"❌ Папка не найдена: {TILES_DIR}")
        print("Распакуй пак в assets/tiny-dungeon/")
        sys.exit(1)

    # Собираем все png файлы по порядку
    files = sorted(f for f in os.listdir(TILES_DIR) if f.endswith(".png"))
    print(f"Найдено спрайтов: {len(files)}")

    rows = (len(files) + COLS - 1) // COLS
    screen = pygame.display.set_mode((COLS * CELL, rows * CELL))
    pygame.display.set_caption("Sprite Viewer — кликай по спрайтам!")
    font = pygame.font.SysFont(None, 22)

    # Загружаем и увеличиваем все спрайты
    sprites = []
    for f in files:
        img = pygame.image.load(os.path.join(TILES_DIR, f)).convert_alpha()
        img = pygame.transform.scale(img, (16 * SCALE, 16 * SCALE))
        sprites.append((f, img))

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            # ✅ Клик по спрайту — печатаем имя файла
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                col = event.pos[0] // CELL
                row = event.pos[1] // CELL
                idx = row * COLS + col
                if idx < len(sprites):
                    print(f"✅ Выбран: {sprites[idx][0]}")

        screen.fill((40, 40, 40))
        for i, (fname, img) in enumerate(sprites):
            col, row = i % COLS, i // COLS
            px, py = col * CELL, row * CELL
            screen.blit(img, (px + 8, py + 2))
            # Номер под спрайтом
            num = fname.replace("tile_", "").replace(".png", "")
            screen.blit(font.render(num, True, (255, 255, 255)), (px + 8, py + 48))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()