import threading
import time
import os
import msvcrt
from game_state import *
from bullet import Bullet
from enemies import spawn_enemies

def clear_screen():
    os.system("cls")

def draw_arena():
    with screen_lock:
        clear_screen()
        print(f"Score: {score['value']}  Misses: {misses['value']}/{MAX_MISSES}  Active Bullets: {3 - bullet_semaphore._value}")
        
        for y in range(HEIGHT):
            line = ""
            for x in range(WIDTH):
                if x == 0 or x == WIDTH - 1:
                    line += "|"
                elif y == HEIGHT - 1:
                    if x == player_x:
                        line += "W"
                    else:
                        line += "-"
                elif (x, y) in bullets:
                    line += "*"
                elif (x, y) in enemies:
                    line += "E"
                else:
                    line += " "
            print(line)
        
        print(f"Controls: Arrow Keys - move, Space - shoot, Q - quit")
        
        if game_over_event.is_set():
            print("\n*** GAME OVER! ***")
            print("Press Q to quit or any other key to continue...")

def render_loop():
    while not game_over_event.is_set():
        draw_arena()
        time.sleep(0.05)
    
    # Показуємо фінальний екран
    draw_arena()

def player_control():
    global player_x
    
    while not game_over_event.is_set():
        if msvcrt.kbhit():
            key = msvcrt.getch()
            
            if key == b'q' or key == b'Q':
                game_over_event.set()
                break
                
            if key == b'\xe0':  # Спеціальні клавіші (стрілки)
                key2 = msvcrt.getch()
                if key2 == b'K':  # Ліва стрілка
                    if player_x > 1:
                        player_x -= 1
                    game_started.set()
                elif key2 == b'M':  # Права стрілка
                    if player_x < WIDTH - 2:
                        player_x += 1
                    game_started.set()
            elif key == b' ':  # Пробіл
                if game_started.is_set():
                    # Перевіряємо, чи можемо стріляти (семафор)
                    if bullet_semaphore.acquire(blocking=False):
                        bullet = Bullet(player_x, HEIGHT - 2, bullets, enemies, screen_lock, bullet_semaphore, score, misses)
                        bullet.start()
                    # Якщо семафор недоступний - просто ігноруємо натискання
        
        time.sleep(0.02)  # Менша затримка для більш responsive керування

def cleanup_threads():
    """Очищення завершених потоків"""
    while not game_over_event.is_set():
        time.sleep(2)
        # Видаляємо неактивні потоки (Python garbage collector зробить це автоматично)

def main():
    print("ThreadWar - Multithreaded Game")
    print("=" * 40)
    print("Use Arrow Keys to move, Space to shoot")
    print("Don't let more than 30 enemies escape!")
    print("Press any arrow key to start...")
    print("=" * 40)
    
    # Запускаємо потоки
    render_thread = threading.Thread(target=render_loop, daemon=True)
    spawn_thread = threading.Thread(target=spawn_enemies, args=(enemies, screen_lock, score, misses, game_started, enemy_semaphore, game_over_event), daemon=True)
    cleanup_thread = threading.Thread(target=cleanup_threads, daemon=True)
    
    render_thread.start()
    spawn_thread.start()
    cleanup_thread.start()
    
    try:
        player_control()
    except KeyboardInterrupt:
        game_over_event.set()
    
    print("\nGame finished!")
    print(f"Final Score: {score['value']}")
    print(f"Enemies escaped: {misses['value']}")
    
    # Даємо час іншим потокам завершитися
    time.sleep(1)

if __name__ == "__main__":
    main()