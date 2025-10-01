import threading
import time
import random
from game_state import HEIGHT, MAX_MISSES

# --- Клас одного ворога ---
class Enemy(threading.Thread):
    def __init__(self, x, enemies_list, screen_lock, misses_dict, game_over_event, enemy_semaphore, speed=0.6):
        super().__init__()
        # Початкові координати
        self.x = x
        self.y = 0  # ворог з’являється зверху (рядок 0)

        # Загальні ігрові структури
        self.enemies_list = enemies_list
        self.screen_lock = screen_lock
        self.misses_dict = misses_dict

        # Стан ворога
        self.alive = True

        # Контроль гри
        self.game_over_event = game_over_event
        self.enemy_semaphore = enemy_semaphore

        # Швидкість руху (чим менше число → тим швидше рухається)
        self.speed = speed

        # Потік-демон (щоб закривався автоматично разом із грою)
        self.daemon = True  

    def run(self):
        try:
            # Додаємо ворога на початкову позицію
            with self.screen_lock:
                if self.alive:
                    self.enemies_list.append((self.x, self.y))
            
            # Основний цикл руху ворога
            while self.y < HEIGHT - 1 and self.alive and not self.game_over_event.is_set():
                time.sleep(self.speed)  # Затримка перед кожним кроком вниз
                
                with self.screen_lock:
                    # Якщо ворог був убитий кулею → прибираємо його
                    if not self.alive:
                        if (self.x, self.y) in self.enemies_list:
                            self.enemies_list.remove((self.x, self.y))
                        break
                    
                    # Прибираємо ворога з поточної позиції
                    if (self.x, self.y) in self.enemies_list:
                        self.enemies_list.remove((self.x, self.y))
                    
                    # Пересуваємо ворога вниз
                    self.y += 1
                    
                    # Якщо ворог досяг нижньої межі
                    if self.y >= HEIGHT - 1:
                        self.misses_dict["value"] += 1  # збільшуємо кількість пропусків
                        if self.misses_dict["value"] >= MAX_MISSES:
                            self.game_over_event.set()  # кінець гри
                        break
                    
                    # Якщо ворог ще живий → додаємо його в нову позицію
                    if self.alive:
                        self.enemies_list.append((self.x, self.y))
            
            # Очищаємо позицію ворога (на випадок завершення)
            with self.screen_lock:
                if (self.x, self.y) in self.enemies_list:
                    self.enemies_list.remove((self.x, self.y))
                    
        except Exception as e:
            print(f"Enemy thread error: {e}")
        finally:
            # Коли потік завершується → звільняємо слот у семафорі
            self.enemy_semaphore.release()


# --- Функція генерації нових ворогів ---
def spawn_enemies(enemies_list, screen_lock, score_dict, misses_dict, game_started, enemy_semaphore, game_over_event, speed=0.8):
    spawn_interval = 1.2  # час між появами ворогів (початковий)

    # Чекаємо, поки гравець зробить перший рух, або 15 секунд
    if not game_started.wait(15):
        game_started.set()
    
    while not game_over_event.is_set() and misses_dict["value"] < MAX_MISSES:
        try:
            # Чекаємо слот у семафорі (максимум 5 ворогів одночасно)
            enemy_semaphore.acquire()
            
            if game_over_event.is_set():
                enemy_semaphore.release()
                break
            
            # Створюємо ворога в випадковій позиції
            x = random.randint(1, 38)  # 1…(WIDTH - 2), щоб не ліз у стінки
            enemy = Enemy(x, enemies_list, screen_lock, misses_dict, game_over_event, enemy_semaphore, speed=speed)
            enemy.start()
            
            # Чекаємо перед створенням наступного ворога
            time.sleep(spawn_interval)
            
            # Поступово ускладнюємо гру:
            # вороги частіше з’являються і швидше рухаються
            spawn_interval = max(0.4, spawn_interval - 0.02)  # мінімум 0.4с між появами
            speed = max(0.3, speed - 0.01)  # мінімальна швидкість (0.3с/крок)
            
        except Exception as e:
            print(f"Enemy spawn error: {e}")
            enemy_semaphore.release()
            break
