import threading
import time
import os
import msvcrt
from game_state import *       # Імпортуємо змінні стану гри (глобальні об'єкти)
from bullet import Bullet      # Клас кулі
from enemies import spawn_enemies  # Функція для створення ворогів

# Функція для очищення екрану (перемальовуємо поле)
def clear_screen():
    os.system("cls")

# Малюємо арену гри (поле + гравець + вороги + кулі)
def draw_arena():
    with screen_lock:  # Блокуємо, щоб потоки не малювали одночасно
        clear_screen()
        # Інфо-рядок: рахунок, кількість пропущених ворогів і активні кулі
        print(f"Score: {score['value']}  Misses: {misses['value']}/{MAX_MISSES}  Active Bullets: {3 - bullet_semaphore._value}")
        
        # Малюємо все поле
        for y in range(HEIGHT):
            line = ""
            for x in range(WIDTH):
                if x == 0 or x == WIDTH - 1:        # Вертикальні межі
                    line += "|"
                elif y == HEIGHT - 1:               # Нижня межа (де стоїть гравець)
                    if x == player_x:
                        line += "W"                 # Гравець
                    else:
                        line += "-"
                elif (x, y) in bullets:             # Якщо тут куля
                    line += "*"
                elif (x, y) in enemies:             # Якщо тут ворог
                    line += "E"
                else:                               # Порожнє місце
                    line += " "
            print(line)
        
        # Інструкції
        print(f"Controls: Arrow Keys - move, Space - shoot, Q - quit")
        
        # Якщо гра закінчена — виводимо повідомлення
        if game_over_event.is_set():
            print("\n*** GAME OVER! ***")
            print("Press Q to quit or any other key to continue...")

# Потік для відображення арени
def render_loop():
    while not game_over_event.is_set():
        draw_arena()
        time.sleep(0.05)  # Затримка для плавного оновлення кадрів
    
    # Показуємо фінальний екран після завершення
    draw_arena()

# Обробка натискань клавіш гравця
def player_control():
    global player_x
    
    while not game_over_event.is_set():
        if msvcrt.kbhit():  # Якщо була натиснута клавіша
            key = msvcrt.getch()
            
            if key == b'q' or key == b'Q':  # Вихід з гри
                game_over_event.set()
                break
                
            if key == b'\xe0':  # Спеціальні клавіші (стрілки)
                key2 = msvcrt.getch()
                if key2 == b'K':  # Ліва стрілка
                    if player_x > 1:
                        player_x -= 1
                    game_started.set()  # Початок гри
                elif key2 == b'M':  # Права стрілка
                    if player_x < WIDTH - 2:
                        player_x += 1
                    game_started.set()
            elif key == b' ':  # Пробіл (постріл)
                if game_started.is_set():  # Стріляти можна лише після старту
                    # Використовуємо семафор (максимум 3 кулі одночасно)
                    if bullet_semaphore.acquire(blocking=False):
                        bullet = Bullet(
                            player_x, HEIGHT - 2, bullets, enemies,
                            screen_lock, bullet_semaphore, score, misses
                        )
                        bullet.start()
                    # Якщо семафор недоступний — кулю не створюємо (обмеження)
        
        time.sleep(0.02)  # Невелика затримка (щоб керування не було занадто чутливим)

# Технічна функція — очищення завершених потоків (насправді Python робить це сам)
def cleanup_threads():
    while not game_over_event.is_set():
        time.sleep(2)

# Основна функція гри
def main():
    print("ThreadWar - Multithreaded Game")
    print("=" * 40)
    print("Use Arrow Keys to move, Space to shoot")
    print("Don't let more than 30 enemies escape!")
    print("Press any arrow key to start...")
    print("=" * 40)
    
    # Запускаємо допоміжні потоки
    render_thread = threading.Thread(target=render_loop, daemon=True)  # Малювання
    spawn_thread = threading.Thread(target=spawn_enemies, args=(enemies, screen_lock, score, misses, game_started, enemy_semaphore, game_over_event), daemon=True)  # Спавн ворогів
    cleanup_thread = threading.Thread(target=cleanup_threads, daemon=True)  # Прибирання
    
    render_thread.start()
    spawn_thread.start()
    cleanup_thread.start()
    
    try:
        player_control()  # Запускаємо керування гравцем (у головному потоці)
    except KeyboardInterrupt:
        game_over_event.set()
    
    # Фінальна статистика
    print("\nGame finished!")
    print(f"Final Score: {score['value']}")
    print(f"Enemies escaped: {misses['value']}")
    
    # Даємо трохи часу іншим потокам завершитися
    time.sleep(1)

# Точка входу
if __name__ == "__main__":
    main()
