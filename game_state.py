import threading

WIDTH = 40
HEIGHT = 20

player_x = WIDTH // 2

bullets = []
enemies = []

# Синхронізація
screen_lock = threading.Lock()
bullet_semaphore = threading.Semaphore(3)  # максимум 3 кулі одночасно
enemy_semaphore = threading.Semaphore(5)   # максимум 5 ворогів одночасно

game_started = threading.Event()
game_over_event = threading.Event()

score = {"value": 0}
misses = {"value": 0}
MAX_MISSES = 30