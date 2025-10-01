import threading
import time
import random
from game_state import HEIGHT, MAX_MISSES

class Enemy(threading.Thread):
    def __init__(self, x, enemies_list, screen_lock, misses_dict, game_over_event, enemy_semaphore, speed=0.6):
        super().__init__()
        self.x = x
        self.y = 0
        self.enemies_list = enemies_list
        self.screen_lock = screen_lock
        self.misses_dict = misses_dict
        self.alive = True
        self.game_over_event = game_over_event
        self.enemy_semaphore = enemy_semaphore
        self.speed = speed
        self.daemon = True  # Потік-демон для коректного завершення

    def run(self):
        try:
            # Додаємо ворога на початкову позицію
            with self.screen_lock:
                if self.alive:
                    self.enemies_list.append((self.x, self.y))
            
            while self.y < HEIGHT - 1 and self.alive and not self.game_over_event.is_set():
                time.sleep(self.speed)
                
                with self.screen_lock:
                    # Перевіряємо, чи ворог ще живий (може бути вбитий кулею)
                    if not self.alive:
                        # Якщо ворог мертвий, видаляємо його зі списку
                        if (self.x, self.y) in self.enemies_list:
                            self.enemies_list.remove((self.x, self.y))
                        break
                    
                    # Видаляємо ворога з поточної позиції
                    if (self.x, self.y) in self.enemies_list:
                        self.enemies_list.remove((self.x, self.y))
                    
                    # Рухаємо ворога вниз
                    old_y = self.y
                    self.y += 1
                    
                    # Перевіряємо, чи ворог не досяг нижньої межі
                    if self.y >= HEIGHT - 1:
                        self.misses_dict["value"] += 1
                        if self.misses_dict["value"] >= MAX_MISSES:
                            self.game_over_event.set()
                        break
                    
                    # Перевіряємо ще раз, чи ворог живий після руху (може бути вбитий під час руху)
                    if not self.alive:
                        break
                    
                    # Додаємо ворога в нову позицію
                    self.enemies_list.append((self.x, self.y))
            
            # Фінальне очищення
            with self.screen_lock:
                if (self.x, self.y) in self.enemies_list:
                    self.enemies_list.remove((self.x, self.y))
                    
        except Exception as e:
            print(f"Enemy thread error: {e}")
        finally:
            # Звільняємо семафор при будь-якому завершенні потоку
            self.enemy_semaphore.release()

def spawn_enemies(enemies_list, screen_lock, score_dict, misses_dict, game_started, enemy_semaphore, game_over_event, speed=0.8):
    spawn_interval = 1.2  # Збільшуємо інтервал між появами ворогів
    
    # Чекаємо старту гравця або 15 секунд
    if not game_started.wait(15):
        game_started.set()
    
    while not game_over_event.is_set() and misses_dict["value"] < MAX_MISSES:
        try:
            # Чекаємо доступний слот для нового ворога
            enemy_semaphore.acquire()
            
            # Перевіряємо ще раз, чи гра не закінчена
            if game_over_event.is_set():
                enemy_semaphore.release()
                break
            
            # Створюємо нового ворога
            x = random.randint(1, 38)  # WIDTH - 2
            enemy = Enemy(x, enemies_list, screen_lock, misses_dict, game_over_event, enemy_semaphore, speed=speed)
            enemy.start()
            
            # Чекаємо перед створенням наступного ворога
            time.sleep(spawn_interval)
            
            # Поступово збільшуємо складність
            spawn_interval = max(0.4, spawn_interval - 0.02)
            speed = max(0.3, speed - 0.01)  # Ворogi стають швидшими, але не занадто
            
        except Exception as e:
            print(f"Enemy spawn error: {e}")
            enemy_semaphore.release()
            break