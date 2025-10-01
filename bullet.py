import threading
import time
from enemies import Enemy

# --- Клас кулі ---
class Bullet(threading.Thread):
    def __init__(self, x, y, bullets_list, enemies_list, screen_lock, semaphore, score_dict, misses_dict):
        super().__init__()
        # Початкові координати кулі (біля гравця)
        self.x = x
        self.y = y

        # Загальні ігрові списки
        self.bullets_list = bullets_list  # активні кулі
        self.enemies_list = enemies_list  # активні вороги

        # Синхронізація
        self.screen_lock = screen_lock
        self.semaphore = semaphore  # максимум 3 кулі одночасно

        # Стан гри
        self.score_dict = score_dict
        self.misses_dict = misses_dict

        # Потік-демон (завершується разом з грою)
        self.daemon = True

    # --- Перевірка колізії з ворогом ---
    def check_collision_at_position(self, x, y):
        """
        Перевіряє, чи куля влучила у ворога на позиції (x, y).
        Якщо так → видаляємо ворога і додаємо очко.
        """
        # Пряма перевірка
        if (x, y) in self.enemies_list:
            self.enemies_list.remove((x, y))
            self.score_dict["value"] += 1
            
            # Шукаємо потік ворога і "вбиваємо" його
            for thread in threading.enumerate():
                if (isinstance(thread, Enemy) and 
                    thread.x == x and thread.y == y and thread.alive):
                    thread.alive = False
                    break
            return True
        
        # Додаткова перевірка навколо (±1 координата) — захист від "пролітання"
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                check_x, check_y = x + dx, y + dy
                if (check_x, check_y) in self.enemies_list:
                    for thread in threading.enumerate():
                        if (isinstance(thread, Enemy) and 
                            thread.x == check_x and thread.y == check_y and thread.alive):
                            self.enemies_list.remove((check_x, check_y))
                            self.score_dict["value"] += 1
                            thread.alive = False
                            return True
        
        return False

    # --- Перевірка шляху кулі ---
    def check_path_collision(self, start_y, end_y):
        """
        Перевіряє, чи куля не пролетіла крізь ворога
        (Бо був баг коли куля просто пролітала наскрізь і не зараховувалася).
        """
        if start_y > end_y:  # Куля летить вгору
            for check_y in range(start_y, end_y - 1, -1):
                if self.check_collision_at_position(self.x, check_y):
                    return True
        return False

    # --- Основний цикл кулі ---
    def run(self):
        try:
            # Додаємо кулю на стартову позицію
            with self.screen_lock:
                self.bullets_list.append((self.x, self.y))
                # Якщо одразу потрапили у ворога
                if self.check_collision_at_position(self.x, self.y):
                    return

            while self.y > 0:  # Поки куля не вилетіла за межі
                time.sleep(0.03)  # Швидкість кулі (менше → швидше)

                with self.screen_lock:
                    # Прибираємо кулю зі старої позиції
                    if (self.x, self.y) in self.bullets_list:
                        self.bullets_list.remove((self.x, self.y))

                    old_y = self.y
                    self.y -= 1  # Рухаємося вгору

                    if self.y <= 0:
                        break  # Вийшла за межу

                    # Перевірка колізій:
                    if self.check_path_collision(old_y, self.y):
                        return  # Влучила по дорозі
                    if self.check_collision_at_position(self.x, self.y):
                        return  # Влучила на новій позиції

                    # Якщо ні в кого не влучила → відмальовуємо
                    self.bullets_list.append((self.x, self.y))

        except Exception as e:
            print(f"Bullet thread error: {e}")
        finally:
            # Завжди видаляємо кулю перед виходом
            with self.screen_lock:
                if (self.x, self.y) in self.bullets_list:
                    self.bullets_list.remove((self.x, self.y))

            # Звільняємо слот у семафорі (щоб можна було стріляти далі)
            self.semaphore.release()
