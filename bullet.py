import threading
import time
from enemies import Enemy

class Bullet(threading.Thread):
    def __init__(self, x, y, bullets_list, enemies_list, screen_lock, semaphore, score_dict, misses_dict):
        super().__init__()
        self.x = x
        self.y = y
        self.bullets_list = bullets_list
        self.enemies_list = enemies_list
        self.screen_lock = screen_lock
        self.semaphore = semaphore
        self.score_dict = score_dict
        self.misses_dict = misses_dict
        self.daemon = True

    def check_collision_at_position(self, x, y):
        """Перевіряє колізію з ворогом на конкретній позиції та навколо неї"""
        # Перевіряємо точну позицію
        if (x, y) in self.enemies_list:
            self.enemies_list.remove((x, y))
            self.score_dict["value"] += 1
            
            # Знаходимо і "вбиваємо" ворога
            for thread in threading.enumerate():
                if (isinstance(thread, Enemy) and 
                    hasattr(thread, 'x') and hasattr(thread, 'y') and
                    hasattr(thread, 'alive') and
                    thread.x == x and thread.y == y and thread.alive):
                    thread.alive = False
                    break
            return True
        
        # ДОДАТКОВА ПЕРЕВІРКА: перевіряємо сусідні позиції (на випадок десинхронізації)
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                check_x, check_y = x + dx, y + dy
                if (check_x, check_y) in self.enemies_list:
                    # Перевіряємо, чи цей ворог справді на цій позиції
                    for thread in threading.enumerate():
                        if (isinstance(thread, Enemy) and 
                            hasattr(thread, 'x') and hasattr(thread, 'y') and
                            hasattr(thread, 'alive') and
                            thread.x == check_x and thread.y == check_y and thread.alive):
                            
                            # Видаляємо ворога
                            self.enemies_list.remove((check_x, check_y))
                            self.score_dict["value"] += 1
                            thread.alive = False
                            return True
        
        return False

    def check_path_collision(self, start_y, end_y):
        """Перевіряє колізію по всьому шляху від start_y до end_y"""
        # Перевіряємо кожну позицію між поточною і новою
        if start_y > end_y:  # куля рухається вгору
            for check_y in range(start_y, end_y - 1, -1):
                if self.check_collision_at_position(self.x, check_y):
                    return True
        return False

    def run(self):
        try:
            # Додаємо кулю на стартову позицію
            with self.screen_lock:
                self.bullets_list.append((self.x, self.y))
                # Перевіряємо колізію на стартовій позиції
                if self.check_collision_at_position(self.x, self.y):
                    return

            while self.y > 0:
                time.sleep(0.03)  # Ще швидший рух кулі
                
                with self.screen_lock:
                    # Видаляємо кулю з поточної позиції
                    if (self.x, self.y) in self.bullets_list:
                        self.bullets_list.remove((self.x, self.y))
                    
                    # Зберігаємо стару позицію
                    old_y = self.y
                    
                    # Рухаємо кулю вгору
                    self.y -= 1
                    
                    # Перевіряємо, чи куля не вилетіла за межі
                    if self.y <= 0:
                        break
                    
                    # ГОЛОВНЕ ВИПРАВЛЕННЯ: перевіряємо колізію по всьому шляху
                    if self.check_path_collision(old_y, self.y):
                        return  # Куля влучила і зникає
                    
                    # Перевіряємо колізію на новій позиції
                    if self.check_collision_at_position(self.x, self.y):
                        return  # Куля влучила і зникає
                    
                    # Додаємо кулю в нову позицію
                    self.bullets_list.append((self.x, self.y))

        except Exception as e:
            print(f"Bullet thread error: {e}")
        finally:
            # Видаляємо кулю з екрану перед завершенням
            with self.screen_lock:
                if (self.x, self.y) in self.bullets_list:
                    self.bullets_list.remove((self.x, self.y))
            
            # ЗАВЖДИ звільняємо семафор
            self.semaphore.release()