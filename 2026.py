import pygame
import math
import sys
import random
import os

# 嘗試載入 OpenCV 與 Numpy 處理影片
try:
    import cv2
    import numpy as np
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False
    print("Warning: 未偵測到 cv2 套件。若要播放破關影片，請執行 'pip install opencv-python numpy'")

# ==========================================
# --- 系統常數設定 (Config) ---
# ==========================================
class Config:
    WIDTH = 800  
    HEIGHT = 600
    FOV = math.pi / 3
    HALF_FOV = FOV / 2
    NUM_RAYS = 160
    MAX_DEPTH = 800 
    DELTA_ANGLE = FOV / NUM_RAYS

    MAP_SIZE = 21
    TILE_SIZE = 100
    MINIMAP_SCALE = 0.15
    MINIMAP_TILE = int(TILE_SIZE * MINIMAP_SCALE)


# ==========================================
# --- 資源管理器 (AssetManager) ---
# ==========================================
class AssetManager:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        
        self.font_large = pygame.font.Font(None, 74)
        self.font_small = pygame.font.Font(None, 36)
        self.font_medium = pygame.font.Font(None, 48)

        self.win_video_path = "破關.mp4"
        if os.path.exists(self.win_video_path) and HAS_CV2:
            self.has_win_video = True
        else:
            self.has_win_video = False
        
        # 載入破關音效 (使用基礎 if-else 判斷檔案是否存在)
        self.snd_win = None
        if os.path.exists("破關.mp3"):
            self.snd_win = pygame.mixer.Sound("破關.mp3")
        elif os.path.exists("破關.wav"):
            self.snd_win = pygame.mixer.Sound("破關.wav")

        # 載入背景音樂
        self.has_bgm = False
        if os.path.exists("開頭.mp3"):
            pygame.mixer.music.load("開頭.mp3")
            self.has_bgm = True
        elif os.path.exists("開頭.wav"):
            pygame.mixer.music.load("開頭.wav")
            self.has_bgm = True

        # 載入走路音效
        self.snd_walk = None
        if os.path.exists("走路.mp3"):
            self.snd_walk = pygame.mixer.Sound("走路.mp3")
        elif os.path.exists("走路.wav"):
            self.snd_walk = pygame.mixer.Sound("走路.wav")

        # 載入驚嚇音效
        self.snd_scream = None
        if os.path.exists("嚇人.mp3"):
            self.snd_scream = pygame.mixer.Sound("嚇人.mp3")
        elif os.path.exists("嚇人.wav"):
            self.snd_scream = pygame.mixer.Sound("嚇人.wav")

        # 載入心跳音效
        self.snd_heartbeat = None
        if os.path.exists("呼吸.mp3"):
            self.snd_heartbeat = pygame.mixer.Sound("呼吸.mp3")
        elif os.path.exists("呼吸.wav"):
            self.snd_heartbeat = pygame.mixer.Sound("呼吸.wav")

        self.cover_img, self.has_cover = self.load_scaled_image("封面.png", width, height)
        self.intro_img, self.has_intro = self.load_scaled_image("介紹.png", width, height)
        self.jumpscare_img, self.has_jumpscare = self.load_scaled_image("嚇人.png", width, height)

        self.treasure_sprite, self.has_treasure_icon = self.load_sprite("卷軸.png")
        self.exit_sprite, self.has_exit_icon = self.load_image("終點.png")
        self.npc_sprite, self.has_npc_icon = self.load_sprite("鬼.png")
        
        if self.has_treasure_icon:
            self.treasure_aspect_ratio = self.treasure_sprite.get_width() / self.treasure_sprite.get_height()
        else:
            self.treasure_aspect_ratio = 1.0
            
        if self.has_npc_icon:
            self.npc_aspect_ratio = self.npc_sprite.get_width() / self.npc_sprite.get_height()
        else:
            self.npc_aspect_ratio = 1.0

        self.wall_tex, self.has_wall_tex = self.load_image("牆壁.png")
        
        self.panorama_w = int(width * (360 / math.degrees(Config.FOV)))
        self.ceil_pan, self.has_ceil_tex = self.create_panorama("天花板.png", self.panorama_w, height // 2)
        self.floor_pan, self.has_floor_tex = self.create_panorama("地板.png", self.panorama_w, height // 2)

        self.bg_darkness = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(height):
            dist_to_center = abs(height // 2 - y)
            ratio = dist_to_center / (height / 2)
            alpha = int(255 - (ratio * 200)) 
            pygame.draw.line(self.bg_darkness, (0, 0, 0, alpha), (0, y), (width, y))

        self.all_questions = self.load_questions()

    def load_image(self, filename):
        try:
            return pygame.image.load(filename).convert(), True
        except:
            return None, False

    def load_scaled_image(self, filename, w, h):
        try:
            img = pygame.image.load(filename).convert()
            return pygame.transform.scale(img, (w, h)), True
        except:
            return None, False

    def load_sprite(self, filename):
        try:
            return pygame.image.load(filename).convert_alpha(), True
        except:
            return None, False

    def create_panorama(self, filename, target_w, target_h):
        try:
            img = pygame.image.load(filename).convert()
            pan = pygame.Surface((target_w, target_h))
            for x in range(0, target_w, img.get_width()):
                for y in range(0, target_h, img.get_height()):
                    pan.blit(img, (x, y))
            return pan, True
        except:
            return None, False

    def load_questions(self):
        questions_config = [
            {"image_file": "題目1.png", "ans_key": pygame.K_b, "ans_char": "B"},
            {"image_file": "題目2.png", "ans_key": pygame.K_a, "ans_char": "A"},
            {"image_file": "題目3.png", "ans_key": pygame.K_c, "ans_char": "C"},
            {"image_file": "題目4.png", "ans_key": pygame.K_b, "ans_char": "B"},
            {"image_file": "題目5.png", "ans_key": pygame.K_b, "ans_char": "B"}
        ]
        questions = []
        for q_conf in questions_config:
            q_data = {}
            q_data["ans_key"] = q_conf["ans_key"]
            q_data["ans_char"] = q_conf["ans_char"]
            
            try:
                img = pygame.image.load(q_conf["image_file"]).convert_alpha()
                target_w = int(self.width * 0.85)
                target_h = int(self.height * 0.85)
                
                scale_w = target_w / img.get_width()
                scale_h = target_h / img.get_height()
                if scale_w < scale_h:
                    scale = scale_w
                else:
                    scale = scale_h
                    
                new_size = (int(img.get_width() * scale), int(img.get_height() * scale))
                q_data["image"] = pygame.transform.smoothscale(img, new_size) 
            except:
                fake_img = pygame.Surface((600, 300))
                fake_img.fill((50, 50, 80))
                pygame.draw.rect(fake_img, (200, 200, 200), fake_img.get_rect(), 5) 
                err_txt1 = self.font_medium.render("[Missing Image]", True, (255, 100, 100))
                err_txt2 = self.font_small.render("Please put '" + q_conf['image_file'] + "' in the folder.", True, (255, 255, 255))
                fake_img.blit(err_txt1, (300 - err_txt1.get_width()//2, 100))
                fake_img.blit(err_txt2, (300 - err_txt2.get_width()//2, 160))
                q_data["image"] = fake_img
                
            questions.append(q_data)
        return questions


# ==========================================
# --- 地圖與尋路系統 (Maze) ---
# ==========================================
class Maze:
    def __init__(self):
        self.grid = []
        self.hidden_exit_col = -1
        self.hidden_exit_row = -1
        self.exit_real_x = 0
        self.exit_real_y = 0

    def generate(self):
        size = Config.MAP_SIZE
        self.grid = [['1' for _ in range(size)] for _ in range(size)]
        def carve_passages(cx, cy):
            directions = [(0, -2), (2, 0), (0, 2), (-2, 0)]
            random.shuffle(directions)
            for dx, dy in directions:
                nx = cx + dx
                ny = cy + dy
                if 1 <= nx < size - 1 and 1 <= ny < size - 1 and self.grid[ny][nx] == '1':
                    self.grid[cy + dy // 2][cx + dx // 2] = '0'
                    self.grid[ny][nx] = '0'
                    carve_passages(nx, ny)

        self.grid[1][1] = '0'
        carve_passages(1, 1)
        
        for y in range(1, size - 1):
            for x in range(1, size - 1):
                if self.grid[y][x] == '1':
                    # 上下是路，左右是牆
                    if self.grid[y-1][x] == '0' and self.grid[y+1][x] == '0' and self.grid[y][x-1] == '1' and self.grid[y][x+1] == '1':
                        if random.random() < 0.15: 
                            self.grid[y][x] = '0'
                    # 左右是路，上下是牆
                    elif self.grid[y][x-1] == '0' and self.grid[y][x+1] == '0' and self.grid[y-1][x] == '1' and self.grid[y+1][x] == '1':
                        if random.random() < 0.15: 
                            self.grid[y][x] = '0'

    def get_empty_spaces(self, min_dist_from_origin=0):
        spaces = []
        for y in range(1, Config.MAP_SIZE - 1):
            for x in range(1, Config.MAP_SIZE - 1):
                if self.grid[y][x] == '0' and (x, y) != (1, 1): 
                    # 畢氏定理算距離
                    dist = math.sqrt((x - 1)**2 + (y - 1)**2)
                    if dist > min_dist_from_origin:
                        spaces.append((x, y))
        random.shuffle(spaces)
        return spaces

    def spawn_exit_farthest_from_player(self, player_x, player_y):
        p_gx = int(player_x / Config.TILE_SIZE)
        p_gy = int(player_y / Config.TILE_SIZE)
        farthest_dist = 0
        farthest_pos = (p_gx, p_gy) 
        
        for y in range(1, Config.MAP_SIZE - 1):
            for x in range(1, Config.MAP_SIZE - 1):
                if self.grid[y][x] == '0':
                    # 畢氏定理算距離
                    dist = math.sqrt((x - p_gx)**2 + (y - p_gy)**2)
                    if dist > farthest_dist:
                        farthest_dist = dist
                        farthest_pos = (x, y)
                        
        self.hidden_exit_col = farthest_pos[0]
        self.hidden_exit_row = farthest_pos[1]
        self.exit_real_x = self.hidden_exit_col * Config.TILE_SIZE + Config.TILE_SIZE // 2
        self.exit_real_y = self.hidden_exit_row * Config.TILE_SIZE + Config.TILE_SIZE // 2
        self.grid[self.hidden_exit_row][self.hidden_exit_col] = '2'

    def check_line_of_sight(self, x1, y1, x2, y2):
        dist = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        if dist == 0: 
            return True
            
        steps = max(1, int(dist / 5)) 
        dx = (x2 - x1) / steps
        dy = (y2 - y1) / steps
        
        cx = x1
        cy = y1
        for _ in range(steps):
            grid_x = int(cx / Config.TILE_SIZE)
            grid_y = int(cy / Config.TILE_SIZE)
            
            if 0 <= grid_x < Config.MAP_SIZE and 0 <= grid_y < Config.MAP_SIZE:
                if self.grid[grid_y][grid_x] == '1' or self.grid[grid_y][grid_x] == '2':
                    return False 
            cx += dx
            cy += dy
            
        return True

    def get_next_step_bfs(self, start_x, start_y, target_x, target_y):
        if start_x == target_x and start_y == target_y:
            return start_x, start_y
            
        queue = []
        queue.append((start_x, start_y))
        
        visited = set()
        visited.add((start_x, start_y))
        
        parent = {}
        found = False
        
        while len(queue) > 0:
            current_pos = queue.pop(0)
            cx = current_pos[0]
            cy = current_pos[1]
            
            if cx == target_x and cy == target_y:
                found = True
                break
            
            dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]
            random.shuffle(dirs) 
            
            for d in dirs:
                dx = d[0]
                dy = d[1]
                nx = cx + dx
                ny = cy + dy
                
                if 0 <= nx < Config.MAP_SIZE and 0 <= ny < Config.MAP_SIZE:
                    if (self.grid[ny][nx] == '0' or self.grid[ny][nx] == '2') and (nx, ny) not in visited:
                        visited.add((nx, ny))
                        parent[(nx, ny)] = (cx, cy)
                        queue.append((nx, ny))
                        
        if found:
            curr = (target_x, target_y)
            path = []
            while curr in parent:
                path.append(curr)
                curr = parent[curr]
                
            if len(path) > 0:
                return path[-1] 
                
        return start_x, start_y


# ==========================================
# --- 實體物件：玩家 (Player) ---
# ==========================================
class Player:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = 2.5  
        self.rotation_speed = 0.04
        self.radius = 20

    def update(self, keys, maze):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: 
            self.angle -= self.rotation_speed
            
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: 
            self.angle += self.rotation_speed
        
        next_x = self.x
        next_y = self.y
        is_moving = False
        
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            next_x += math.cos(self.angle) * self.speed
            next_y += math.sin(self.angle) * self.speed
            is_moving = True

        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            next_x -= math.cos(self.angle) * self.speed
            next_y -= math.sin(self.angle) * self.speed
            is_moving = True

        # X 軸碰撞判定
        if next_x > self.x:
            check_x = next_x + self.radius
        else:
            check_x = next_x - self.radius
            
        grid_y_curr = int(self.y / Config.TILE_SIZE)
        grid_x_next = int(check_x / Config.TILE_SIZE)
        
        if 0 <= grid_x_next < Config.MAP_SIZE:
            if maze.grid[grid_y_curr][grid_x_next] != '1' and maze.grid[grid_y_curr][grid_x_next] != '2':
                self.x = next_x
            
        # Y 軸碰撞判定
        if next_y > self.y:
            check_y = next_y + self.radius
        else:
            check_y = next_y - self.radius
            
        grid_x_curr = int(self.x / Config.TILE_SIZE)
        grid_y_next = int(check_y / Config.TILE_SIZE)
        
        if 0 <= grid_y_next < Config.MAP_SIZE:
            if maze.grid[grid_y_next][grid_x_curr] != '1' and maze.grid[grid_y_next][grid_x_curr] != '2':
                self.y = next_y
            
        return is_moving


# ==========================================
# --- 實體物件：寶物 (Treasure) ---
# ==========================================
class Treasure:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.type = "treasure"

    def relocate(self, player_x, player_y, maze):
        empty_spaces = []
        p_gx = int(player_x / Config.TILE_SIZE)
        p_gy = int(player_y / Config.TILE_SIZE)
        
        for y in range(1, Config.MAP_SIZE - 1):
            for x in range(1, Config.MAP_SIZE - 1):
                if maze.grid[y][x] == '0':
                    if x != maze.hidden_exit_col or y != maze.hidden_exit_row:
                        dist = math.sqrt((x - p_gx)**2 + (y - p_gy)**2)
                        if dist > 2:
                            empty_spaces.append((x, y))
                        
        if len(empty_spaces) > 0:
            new_space = random.choice(empty_spaces)
            self.x = new_space[0] * Config.TILE_SIZE + Config.TILE_SIZE // 2
            self.y = new_space[1] * Config.TILE_SIZE + Config.TILE_SIZE // 2


# ==========================================
# --- 實體物件：怪物 (NPC) ---
# ==========================================
class NPC:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.type = "npc"
        self.grid_x = int(x / Config.TILE_SIZE)
        self.grid_y = int(y / Config.TILE_SIZE)
        self.target_grid_x = self.grid_x
        self.target_grid_y = self.grid_y
        self.angle = 0
        self.base_speed = 1.2   
        self.chase_speed = 1.6 
        self.speed = 1.2
        self.prev_grid = None
        self.state = "roaming"  
        self.chase_timer = 0
        self.last_seen_x = 0
        self.last_seen_y = 0
        self.sway_offset = 0.0 
        self.chase_target_gx = None  
        self.chase_target_gy = None  

    def update(self, player_x, player_y, maze, is_player_exposed, force_chase=False):
        dist_to_player = math.sqrt((player_x - self.x)**2 + (player_y - self.y)**2)
        has_los = maze.check_line_of_sight(self.x, self.y, player_x, player_y)
        
        # --- 1. 狀態更新 ---
        if force_chase:
            self.state = "chasing"
            self.chase_timer = 180
            self.last_seen_x = player_x
            self.last_seen_y = player_y
            self.speed = self.chase_speed
        elif has_los:
            self.state = "chasing"
            self.chase_timer = 180 
            self.last_seen_x = player_x
            self.last_seen_y = player_y
            self.speed = self.chase_speed
        elif is_player_exposed:
            self.state = "chasing"
            self.chase_timer = 180 
            self.last_seen_x = player_x
            self.last_seen_y = player_y
            self.speed = self.base_speed
        else:
            if self.chase_timer > 0:
                self.chase_timer -= 1
                if self.chase_timer <= 0:
                    self.state = "roaming"
                    self.speed = self.base_speed
                    self.target_grid_x = int(self.x / Config.TILE_SIZE)
                    self.target_grid_y = int(self.y / Config.TILE_SIZE)
                    self.chase_target_gx = None
                    self.chase_target_gy = None
                    
        # --- 2. 決定精確目標點與是否允許平滑轉彎 ---
        target_x = self.x
        target_y = self.y
        smooth_turn = False

        if has_los and not force_chase:
            target_x = self.last_seen_x
            target_y = self.last_seen_y
            smooth_turn = True
            self.chase_target_gx = None
            self.chase_target_gy = None
            
        elif self.state == "chasing":
            self.grid_x = int(self.x / Config.TILE_SIZE)
            self.grid_y = int(self.y / Config.TILE_SIZE)
            target_gx = int(self.last_seen_x / Config.TILE_SIZE)
            target_gy = int(self.last_seen_y / Config.TILE_SIZE)

            if self.grid_x == target_gx and self.grid_y == target_gy:
                target_x = self.last_seen_x
                target_y = self.last_seen_y
                smooth_turn = True
            else:
                if self.chase_target_gx == None or self.chase_target_gy == None:
                    self.chase_target_gx = self.grid_x
                    self.chase_target_gy = self.grid_y

                milestone_x = self.chase_target_gx * Config.TILE_SIZE + Config.TILE_SIZE // 2
                milestone_y = self.chase_target_gy * Config.TILE_SIZE + Config.TILE_SIZE // 2

                dist_to_milestone = math.sqrt((milestone_x - self.x)**2 + (milestone_y - self.y)**2)
                
                if dist_to_milestone <= self.speed * 1.5:
                    self.x = milestone_x
                    self.y = milestone_y 
                    next_gx, next_gy = maze.get_next_step_bfs(self.chase_target_gx, self.chase_target_gy, target_gx, target_gy)
                    
                    if next_gx == self.chase_target_gx and next_gy == self.chase_target_gy:
                        if not force_chase:
                            self.chase_timer = 0
                            self.state = "roaming"
                            self.speed = self.base_speed
                            self.target_grid_x = self.grid_x
                            self.target_grid_y = self.grid_y
                            self.chase_target_gx = None
                            self.chase_target_gy = None
                    else:
                        self.chase_target_gx = next_gx
                        self.chase_target_gy = next_gy
                        milestone_x = self.chase_target_gx * Config.TILE_SIZE + Config.TILE_SIZE // 2
                        milestone_y = self.chase_target_gy * Config.TILE_SIZE + Config.TILE_SIZE // 2

                target_x = milestone_x
                target_y = milestone_y
                smooth_turn = False 
                
        else: # Roaming (巡邏模式)
            milestone_x = self.target_grid_x * Config.TILE_SIZE + Config.TILE_SIZE // 2
            milestone_y = self.target_grid_y * Config.TILE_SIZE + Config.TILE_SIZE // 2

            dist_to_milestone = math.sqrt((milestone_x - self.x)**2 + (milestone_y - self.y)**2)
            
            if dist_to_milestone <= self.speed * 1.5:
                self.x = milestone_x
                self.y = milestone_y
                self.grid_x = self.target_grid_x
                self.grid_y = self.target_grid_y

                neighbors = []
                dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]
                for d in dirs:
                    nx = self.grid_x + d[0]
                    ny = self.grid_y + d[1]
                    if 0 <= nx < Config.MAP_SIZE and 0 <= ny < Config.MAP_SIZE:
                        if maze.grid[ny][nx] == '0' or maze.grid[ny][nx] == '2':
                            neighbors.append((nx, ny))

                if len(neighbors) > 1 and self.prev_grid in neighbors:
                    neighbors.remove(self.prev_grid)

                if len(neighbors) > 0:
                    next_step = random.choice(neighbors)
                    self.prev_grid = (self.grid_x, self.grid_y)
                    self.target_grid_x = next_step[0]
                    self.target_grid_y = next_step[1]
                    milestone_x = self.target_grid_x * Config.TILE_SIZE + Config.TILE_SIZE // 2
                    milestone_y = self.target_grid_y * Config.TILE_SIZE + Config.TILE_SIZE // 2

            target_x = milestone_x
            target_y = milestone_y
            smooth_turn = False

        # --- 3. 執行轉向與移動 ---
        dist_to_target = math.sqrt((target_x - self.x)**2 + (target_y - self.y)**2)
        if dist_to_target > 0:
            target_angle = math.atan2(target_y - self.y, target_x - self.x)
            if smooth_turn:
                diff = (target_angle - self.angle + math.pi) % (2 * math.pi) - math.pi
                self.angle += diff * 0.15
            else:
                self.angle = target_angle

        # 移動計算
        next_nx = self.x + math.cos(self.angle) * self.speed
        next_ny = self.y + math.sin(self.angle) * self.speed
        
        # 碰撞判定
        npc_margin = 15 
        
        if math.cos(self.angle) > 0:
            check_nx = next_nx + npc_margin
        else:
            check_nx = next_nx - npc_margin
            
        grid_y_curr = int(self.y / Config.TILE_SIZE)
        grid_x_next = int(check_nx / Config.TILE_SIZE)
        
        if 0 <= grid_x_next < Config.MAP_SIZE and maze.grid[grid_y_curr][grid_x_next] != '1':
            self.x = next_nx

        if math.sin(self.angle) > 0:
            check_ny = next_ny + npc_margin
        else:
            check_ny = next_ny - npc_margin
            
        grid_x_curr = int(self.x / Config.TILE_SIZE)
        grid_y_next = int(check_ny / Config.TILE_SIZE)
        
        if 0 <= grid_y_next < Config.MAP_SIZE and maze.grid[grid_y_next][grid_x_curr] != '1':
            self.y = next_ny

        self.sway_offset += 0.1
        
        if dist_to_player < Config.TILE_SIZE * 0.6:
            return True
        else:
            return False


# ==========================================
# --- 遊戲主引擎 (GameEngine) ---
# ==========================================
class GameEngine:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        
        self.walk_channel = pygame.mixer.Channel(5) 
        self.heartbeat_channel = pygame.mixer.Channel(6)

        infoObject = pygame.display.Info()
        Config.WIDTH = infoObject.current_w
        Config.HEIGHT = infoObject.current_h
        
        self.screen = pygame.display.set_mode((Config.WIDTH, Config.HEIGHT), pygame.FULLSCREEN)
        pygame.display.set_caption("20:26")
        self.clock = pygame.time.Clock()

        self.assets = AssetManager(Config.WIDTH, Config.HEIGHT)
        
        self.game_state = "TITLE"
        self.maze = Maze()
        self.player = None
        
        self.treasures = []
        self.npc = None
        
        self.time_accumulator = 0 
        self.map_cooldown = 0 
        self.footstep_timer = 0
        self.show_minimap = False

        self.treasures_collected = 0 
        self.active_treasure = None 
        self.active_question = None 
        self.remaining_questions = [] 

        self.password_sequence = "" 
        self.typed_password = ""    
        self.password_strikes = 0             
        self.password_lockout_timer = 0       
        self.wrong_password_timer = 0 
        
        # 增益與減益系統計時器
        self.player_speed_timer = 0
        self.ghost_disabled_timer = 0
        self.treasure_hint_timer = 0
        self.ghost_enraged_timer = 0

        self.win_cap = None
        self.video_timer = 0
        self.video_ended = False
        self.current_win_frame = None

        self.popup_msg = ""
        self.popup_color = (255, 255, 255)
        self.popup_timer = 0
        self.warning_pulse = 0.0

        if self.assets.has_bgm:
            pygame.mixer.music.play(-1) 

        self.reset_game()
        self.game_state = "TITLE"

    def reset_game(self):
        self.maze.generate()
        self.maze.hidden_exit_col = -1
        self.maze.hidden_exit_row = -1
        self.maze.exit_real_x = 0
        self.maze.exit_real_y = 0
        
        self.player = Player(1.5 * Config.TILE_SIZE, 1.5 * Config.TILE_SIZE, math.pi / 4)
        
        self.treasures.clear()
        spaces = self.maze.get_empty_spaces()
        
        for space in spaces:
            if len(self.treasures) >= 8: 
                break 
            
            too_close = False
            for t in self.treasures:
                dist = math.sqrt((space[0] - (t.x // Config.TILE_SIZE))**2 + (space[1] - (t.y // Config.TILE_SIZE))**2)
                if dist < 3: 
                    too_close = True
                    break
                    
            if not too_close:
                new_treasure = Treasure(space[0] * Config.TILE_SIZE + Config.TILE_SIZE // 2, 
                                        space[1] * Config.TILE_SIZE + Config.TILE_SIZE // 2)
                self.treasures.append(new_treasure)

        far_spaces = []
        for s in spaces:
            dist = math.sqrt((s[0]-1)**2 + (s[1]-1)**2)
            if dist > 8:
                far_spaces.append(s)
                
        if len(far_spaces) > 0:
            npc_sp = random.choice(far_spaces)
        else:
            npc_sp = (Config.MAP_SIZE - 2, Config.MAP_SIZE - 2) 
            
        self.npc = NPC(npc_sp[0] * Config.TILE_SIZE + Config.TILE_SIZE // 2, 
                       npc_sp[1] * Config.TILE_SIZE + Config.TILE_SIZE // 2)
        
        self.treasures_collected = 0
        self.active_treasure = None
        self.active_question = None
        
        # 複製題庫
        self.remaining_questions = []
        for q in self.assets.all_questions:
            self.remaining_questions.append(q)
        
        self.password_sequence = ""
        self.typed_password = ""
        self.password_strikes = 0
        self.password_lockout_timer = 0
        
        self.player_speed_timer = 0
        self.ghost_disabled_timer = 0
        self.treasure_hint_timer = 0
        self.ghost_enraged_timer = 0
        
        self.popup_timer = 0
        self.map_cooldown = 0
        self.warning_pulse = 0.0
        self.show_minimap = False
        
        if self.win_cap:
            self.win_cap.release()
            self.win_cap = None

        self.game_state = "PLAYING"
        self.time_accumulator = 0

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.game_state == "EXIT_INPUT":
                        self.game_state = "PLAYING"
                        self.typed_password = "" 
                        self.player.x -= math.cos(self.player.angle) * Config.TILE_SIZE * 0.5
                        self.player.y -= math.sin(self.player.angle) * Config.TILE_SIZE * 0.5
                    elif self.game_state == "FULL_MAP":
                        self.game_state = "PLAYING"
                        self.map_cooldown = 60000 
                    else:
                        return False 
                
                elif event.key == pygame.K_p:
                    if self.game_state == "PLAYING" or self.game_state == "FULL_MAP" or self.game_state == "EXIT_INPUT":
                        if self.show_minimap:
                            self.show_minimap = False
                        else:
                            self.show_minimap = True

                elif self.game_state == "TITLE":
                    if event.key == pygame.K_RETURN:
                        self.game_state = "INTRO"

                elif self.game_state == "INTRO":
                    if event.key == pygame.K_RETURN:
                        self.reset_game() 
                        if self.assets.has_bgm:
                            pygame.mixer.music.stop() 

                elif self.game_state == "QUIZ":
                    valid_keys = [pygame.K_a, pygame.K_b, pygame.K_c, pygame.K_d]
                    if event.key in valid_keys:
                        if event.key == self.active_question["ans_key"]:
                            self.treasures.remove(self.active_treasure)
                            self.treasures_collected += 1
                            self.password_sequence += self.active_question["ans_char"]
                            self.remaining_questions.remove(self.active_question)
                            
                            if self.treasures_collected < 4:
                                self.popup_msg = "Fragment Collected! (" + str(self.treasures_collected) + "/4)"
                                self.popup_color = (0, 255, 0) 
                            else:
                                self.popup_msg = "Map Complete! Exit Revealed!"
                                self.popup_color = (255, 215, 0) 
                                self.maze.spawn_exit_farthest_from_player(self.player.x, self.player.y)
                                self.treasures.clear() 
                                self.npc.base_speed = self.npc.chase_speed
                                self.npc.speed = self.npc.chase_speed
                                
                            self.popup_timer = 180 
                            self.game_state = "PLAYING"
                        else:
                            self.active_treasure.relocate(self.player.x, self.player.y, self.maze)
                            self.popup_msg = "Incorrect answer! Treasure relocated."
                            self.popup_color = (255, 50, 50) 
                            self.popup_timer = 180 
                            self.game_state = "PLAYING"
                        
                        self.active_treasure = None
                        self.active_question = None
                            
                elif self.game_state == "EXIT_INPUT":
                    if self.password_lockout_timer <= 0:
                        if event.key == pygame.K_BACKSPACE:
                            self.typed_password = self.typed_password[:-1]
                        elif event.key == pygame.K_RETURN:
                            if len(self.typed_password) == 4:
                                if self.typed_password == self.password_sequence:
                                    self.game_state = "WON"
                                    self.walk_channel.stop()
                                    self.heartbeat_channel.stop()
                                    if self.assets.has_win_video:
                                        self.win_cap = cv2.VideoCapture(self.assets.win_video_path)
                                        fps = self.win_cap.get(cv2.CAP_PROP_FPS)
                                        if fps > 0:
                                            self.frame_delay = 1000 / fps
                                        else:
                                            self.frame_delay = 1000 / 30
                                        self.video_timer = 0
                                        self.video_ended = False
                                    if self.assets.snd_win:
                                        self.assets.snd_win.play()
                                else:
                                    self.password_strikes += 1
                                    if self.password_strikes >= 3:
                                        self.password_lockout_timer = 60000 
                                        self.password_strikes = 0 
                                    else:
                                        self.wrong_password_timer = 120 
                                    self.typed_password = ""
                        else:
                            char = event.unicode.upper()
                            if char == "A" or char == "B" or char == "C" or char == "D":
                                if len(self.typed_password) < 4:
                                    self.typed_password += char

                elif self.game_state == "GAME_OVER" and event.key == pygame.K_SPACE:
                    if self.assets.has_bgm:
                        pygame.mixer.music.play(-1) 
                    self.walk_channel.stop()
                    self.heartbeat_channel.stop()
                    
                    if self.assets.snd_scream:
                        self.assets.snd_scream.stop()
                        
                    self.game_state = "TITLE"
                    
                elif event.key == pygame.K_m:
                    if self.game_state == "PLAYING" and self.treasures_collected == 4:
                        if self.map_cooldown <= 0:
                            self.game_state = "FULL_MAP"
                        else:
                            self.popup_msg = "Map cooldown: " + str(int(self.map_cooldown / 1000) + 1) + "s"
                            self.popup_color = (255, 100, 100)
                            self.popup_timer = 120
                    elif self.game_state == "FULL_MAP":
                        self.game_state = "PLAYING"
                        self.map_cooldown = 60000 
        return True

    def update(self, dt):
        if self.footstep_timer > 0:
            self.footstep_timer -= dt
            
        if self.password_lockout_timer > 0:
            self.password_lockout_timer -= dt
            
        if self.player_speed_timer > 0:
            self.player_speed_timer -= dt
            if self.player_speed_timer <= 0:
                self.player.speed = 2.5 
                
        if self.ghost_disabled_timer > 0:
            self.ghost_disabled_timer -= dt
            
        if self.treasure_hint_timer > 0:
            self.treasure_hint_timer -= dt
            
        if self.ghost_enraged_timer > 0:
            self.ghost_enraged_timer -= dt

        if self.game_state == "WON" and self.assets.has_win_video and not self.video_ended:
            if self.win_cap and self.win_cap.isOpened():
                self.video_timer += dt
                if self.video_timer >= self.frame_delay:
                    self.video_timer %= max(1, self.frame_delay) 
                    ret, frame = self.win_cap.read()
                    if ret:
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        self.current_win_frame = pygame.surfarray.make_surface(frame_rgb.swapaxes(0, 1))
                    else:
                        self.video_ended = True
                        self.win_cap.release()
                        if self.assets.snd_win:
                            self.assets.snd_win.stop()
                        if self.assets.has_bgm:
                            pygame.mixer.music.play(-1) 
                        self.walk_channel.stop()
                        self.heartbeat_channel.stop()
                        self.game_state = "TITLE"

        if self.game_state == "PLAYING" or self.game_state == "FULL_MAP" or self.game_state == "EXIT_INPUT":
            self.time_accumulator += dt 
            
            if self.time_accumulator >= 1226000:
                if self.assets.snd_walk: 
                    self.walk_channel.stop() 
                if self.assets.snd_scream: 
                    self.assets.snd_scream.play()
                self.heartbeat_channel.stop() 
                self.game_state = "GAME_OVER"
                return 

            if self.map_cooldown > 0: 
                self.map_cooldown -= dt

            if self.game_state == "PLAYING":
                is_moving = self.player.update(pygame.key.get_pressed(), self.maze)
                if is_moving:
                    if self.assets.snd_walk and not self.walk_channel.get_busy():
                        self.walk_channel.play(self.assets.snd_walk)
                else:
                    if self.assets.snd_walk: 
                        self.walk_channel.stop() 
            else:
                if self.assets.snd_walk: 
                    self.walk_channel.stop()

            if self.ghost_disabled_timer > 0:
                caught = False
                npc_is_near = False
            else:
                is_player_exposed = False
                if self.game_state == "FULL_MAP" or self.game_state == "EXIT_INPUT":
                    is_player_exposed = True
                    
                force_chase = False
                if self.ghost_enraged_timer > 0:
                    force_chase = True
                
                caught = self.npc.update(self.player.x, self.player.y, self.maze, is_player_exposed, force_chase)
                
                dist_to_npc = math.sqrt((self.player.x - self.npc.x)**2 + (self.player.y - self.npc.y)**2)
                if dist_to_npc < 500:
                    npc_is_near = True
                else:
                    npc_is_near = False

            if caught:
                if self.assets.snd_walk: 
                    self.walk_channel.stop() 
                if self.assets.snd_scream: 
                    self.assets.snd_scream.play()
                self.heartbeat_channel.stop() 
                self.game_state = "GAME_OVER"

            if npc_is_near and (self.game_state == "PLAYING" or self.game_state == "FULL_MAP" or self.game_state == "EXIT_INPUT"):
                if self.assets.snd_heartbeat and not self.heartbeat_channel.get_busy():
                    self.heartbeat_channel.play(self.assets.snd_heartbeat)
                self.warning_pulse += 0.05
            else:
                if self.assets.snd_heartbeat: 
                    self.heartbeat_channel.stop()
                self.warning_pulse = 0.0

            if self.game_state != "GAME_OVER": 
                for t in self.treasures:
                    dist = math.sqrt((self.player.x - t.x)**2 + (self.player.y - t.y)**2)
                    if dist < Config.TILE_SIZE * 0.5 and self.game_state == "PLAYING":
                        if self.assets.snd_walk: 
                            self.walk_channel.stop() 
                        
                        safe_to_gamble = False
                        if (self.treasures_collected + len(self.treasures) - 1) >= 4:
                            safe_to_gamble = True
                            
                        roll = random.randint(1, 100)
                        
                        if safe_to_gamble == False or roll <= 80:
                            self.active_treasure = t
                            if len(self.remaining_questions) > 0:
                                self.active_question = random.choice(self.remaining_questions)
                                self.game_state = "QUIZ"
                            else:
                                self.treasures.remove(t)
                        else:
                            t.relocate(self.player.x, self.player.y, self.maze)
                            
                            self.player_speed_timer = 0
                            self.ghost_disabled_timer = 0
                            self.treasure_hint_timer = 0
                            self.ghost_enraged_timer = 0
                            self.player.speed = 2.5  
                            
                            if roll <= 90:
                                buff_type = random.randint(1, 3)
                                if buff_type == 1:
                                    self.player.speed = 4.0
                                    self.player_speed_timer = 30000
                                    self.popup_msg = "BUFF: Speed UP (30s)!"
                                elif buff_type == 2:
                                    self.ghost_disabled_timer = 30000
                                    self.popup_msg = "BUFF: Ghost Banished (30s)!"
                                else:
                                    self.treasure_hint_timer = 30000
                                    self.popup_msg = "BUFF: Treasure Radar (30s)!"
                                self.popup_color = (0, 255, 255)
                            else:
                                nurf_type = random.randint(1, 3)
                                if nurf_type == 1:
                                    self.player.speed = 1.6
                                    self.player_speed_timer = 30000
                                    self.popup_msg = "NURF: Speed DOWN (30s)!"
                                elif nurf_type == 2:
                                    self.ghost_enraged_timer = 30000
                                    self.popup_msg = "NURF: Ghost Enraged (30s)!"
                                else:
                                    self.time_accumulator += 180000 
                                    self.popup_msg = "NURF: Time Penalty (+3 mins)!"
                                self.popup_color = (255, 50, 50)
                            
                            self.popup_timer = 180
                        
                        break 
                        
                if self.maze.hidden_exit_col != -1 and self.maze.grid[self.maze.hidden_exit_row][self.maze.hidden_exit_col] == '2':
                    dist_to_exit = math.sqrt((self.player.x - self.maze.exit_real_x)**2 + (self.player.y - self.maze.exit_real_y)**2)
                    if dist_to_exit < Config.TILE_SIZE * 0.9: 
                        if self.game_state == "PLAYING": 
                            if self.assets.snd_walk: 
                                self.walk_channel.stop() 
                            self.game_state = "EXIT_INPUT"
                            self.typed_password = "" 
                            self.wrong_password_timer = 0
                    elif dist_to_exit > Config.TILE_SIZE * 1.3 and self.game_state == "EXIT_INPUT":
                        self.game_state = "PLAYING" 
                        self.typed_password = "" 

    def draw_3d_scene(self):
        z_buffer = []
        for i in range(Config.NUM_RAYS):
            z_buffer.append(float('inf'))
        
        if self.assets.has_ceil_tex or self.assets.has_floor_tex:
            angle_deg = math.degrees(self.player.angle) % 360
            offset_x = int((angle_deg / 360) * self.assets.panorama_w)

            if self.assets.has_ceil_tex:
                self.screen.blit(self.assets.ceil_pan, (-offset_x, 0))
                if offset_x > self.assets.panorama_w - Config.WIDTH:
                    self.screen.blit(self.assets.ceil_pan, (-offset_x + self.assets.panorama_w, 0))
            if self.assets.has_floor_tex:
                self.screen.blit(self.assets.floor_pan, (-offset_x, Config.HEIGHT // 2))
                if offset_x > self.assets.panorama_w - Config.WIDTH:
                    self.screen.blit(self.assets.floor_pan, (-offset_x + self.assets.panorama_w, Config.HEIGHT // 2))
            
            self.screen.blit(self.assets.bg_darkness, (0, 0))
        else:
            self.screen.fill((0, 0, 0))
        
        start_angle = self.player.angle - Config.HALF_FOV
        for ray in range(Config.NUM_RAYS):
            for depth in range(1, Config.MAX_DEPTH, 2):
                target_x = self.player.x + math.cos(start_angle) * depth
                target_y = self.player.y + math.sin(start_angle) * depth

                col = int(target_x / Config.TILE_SIZE)
                row = int(target_y / Config.TILE_SIZE)

                if 0 <= col < Config.MAP_SIZE and 0 <= row < Config.MAP_SIZE:
                    cell_value = self.maze.grid[row][col]
                    if cell_value == '1' or cell_value == '2': 
                        z_buffer[ray] = depth 
                        depth *= math.cos(self.player.angle - start_angle)
                        wall_height = 21000 / (depth + 0.0001)
                        
                        dist_dark = depth * 0.5 
                        
                        if 255 - dist_dark > 0:
                            base_brightness = 255 - dist_dark
                        else:
                            base_brightness = 0
                            
                        center_offset = abs(ray - (Config.NUM_RAYS / 2)) / (Config.NUM_RAYS / 2) 
                        angle_falloff = 0.15 + 0.85 * (1.0 - (center_offset ** 2)) 
                        color_intensity = int(base_brightness * angle_falloff)
                        
                        rect_width = Config.WIDTH / Config.NUM_RAYS
                        draw_y = (Config.HEIGHT / 2) - (wall_height / 2)
                        
                        tex = None
                        if cell_value == '1':
                            if self.assets.has_wall_tex:
                                tex = self.assets.wall_tex
                        else:
                            if self.assets.has_exit_icon:
                                tex = self.assets.exit_sprite

                        if tex != None:
                            hit_x_mod = target_x % Config.TILE_SIZE
                            hit_y_mod = target_y % Config.TILE_SIZE
                            
                            min_x = min(hit_x_mod, Config.TILE_SIZE - hit_x_mod)
                            min_y = min(hit_y_mod, Config.TILE_SIZE - hit_y_mod)
                            
                            if min_x < min_y:
                                tex_x = int((hit_y_mod / Config.TILE_SIZE) * tex.get_width())
                            else:
                                tex_x = int((hit_x_mod / Config.TILE_SIZE) * tex.get_width())
                                
                            if tex_x < 0:
                                tex_x = 0
                            elif tex_x > tex.get_width() - 1:
                                tex_x = tex.get_width() - 1
                                
                            safe_wall_height = int(wall_height)
                            if safe_wall_height > 8000:
                                safe_wall_height = 8000
                                
                            if safe_wall_height > 0:
                                tex_col = tex.subsurface((tex_x, 0, 1, tex.get_height()))
                                scaled_col = pygame.transform.scale(tex_col, (int(rect_width) + 1, safe_wall_height))
                                self.screen.blit(scaled_col, (ray * rect_width, draw_y))
                                
                                shadow_alpha = 255 - color_intensity
                                if shadow_alpha > 0:
                                    shadow = pygame.Surface((int(rect_width) + 1, safe_wall_height))
                                    shadow.set_alpha(shadow_alpha)
                                    shadow.fill((0, 0, 0))
                                    self.screen.blit(shadow, (ray * rect_width, draw_y))
                        else:
                            if cell_value == '1':
                                color = (color_intensity, color_intensity, color_intensity)
                            else:
                                color = (0, color_intensity, 0)
                                
                            pygame.draw.rect(self.screen, color, (ray * rect_width, draw_y, rect_width, wall_height))
                        break
            start_angle += Config.DELTA_ANGLE

        all_entities = []
        for t in self.treasures:
            all_entities.append(t)
            
        if self.ghost_disabled_timer <= 0:
            all_entities.append(self.npc)
            
        # 大學生風格的手寫排序輔助函式
        def get_entity_distance(e):
            return math.sqrt((e.x - self.player.x)**2 + (e.y - self.player.y)**2)
            
        all_entities.sort(key=get_entity_distance, reverse=True)
        sorted_entities = all_entities
        
        for e in sorted_entities:
            dx = e.x - self.player.x
            dy = e.y - self.player.y
            dist = math.sqrt(dx**2 + dy**2)

            sprite_angle = math.atan2(dy, dx) - self.player.angle
            while sprite_angle > math.pi: 
                sprite_angle -= 2 * math.pi
            while sprite_angle < -math.pi: 
                sprite_angle += 2 * math.pi

            if abs(sprite_angle) < Config.FOV / 1.5:
                ortho_dist = dist * math.cos(sprite_angle)
                if ortho_dist <= 0: 
                    continue
                
                base_h = 21000 / ortho_dist
                
                if e.type == "npc":
                    is_custom_img = self.assets.has_npc_icon
                    raw_img = self.assets.npc_sprite
                    aspect = self.assets.npc_aspect_ratio
                    s_height = base_h * 1.2 
                    s_width = s_height * aspect
                    
                    dist_dark = ortho_dist * 0.2 
                    if 255 - dist_dark > 50:
                        base_brightness = 255 - dist_dark
                    else:
                        base_brightness = 50
                        
                    center_offset = abs(sprite_angle) / Config.HALF_FOV 
                    temp_falloff = 1.0 - (center_offset ** 2)
                    if temp_falloff < 0:
                        temp_falloff = 0
                    angle_falloff = 0.2 + 0.8 * temp_falloff
                    
                    sprite_brightness = int(base_brightness * angle_falloff) + 50
                    if sprite_brightness > 255:
                        sprite_brightness = 255
                        
                else: 
                    is_custom_img = self.assets.has_treasure_icon
                    raw_img = self.assets.treasure_sprite
                    aspect = self.assets.treasure_aspect_ratio
                    s_height = base_h * 0.35 
                    s_width = s_height * aspect
                    
                    dist_dark = ortho_dist * 0.5
                    if 255 - dist_dark > 0:
                        base_brightness = 255 - dist_dark
                    else:
                        base_brightness = 0
                        
                    center_offset = abs(sprite_angle) / Config.HALF_FOV 
                    temp_falloff = 1.0 - (center_offset ** 2)
                    if temp_falloff < 0:
                        temp_falloff = 0
                    angle_falloff = 0.15 + 0.85 * temp_falloff
                    
                    sprite_brightness = int(base_brightness * angle_falloff)
                
                sprite_screen_width = int(s_width)
                sprite_screen_height = int(s_height)
                
                if sprite_screen_height <= 0 or sprite_screen_width <= 0: 
                    continue

                screen_x = Config.WIDTH / 2 + (sprite_angle / Config.HALF_FOV) * (Config.WIDTH / 2)
                left_x = int(screen_x - sprite_screen_width / 2)
                
                draw_y_offset = 0
                if e.type == "npc":
                    draw_y_offset = math.sin(e.sway_offset) * 20
                    
                top_y = (Config.HEIGHT / 2) + (base_h / 2) - sprite_screen_height + draw_y_offset

                if is_custom_img:
                    scaled_sprite = pygame.transform.scale(raw_img, (sprite_screen_width, sprite_screen_height)).copy()
                    dark_surface = pygame.Surface(scaled_sprite.get_size(), flags=pygame.SRCALPHA)
                    dark_surface.fill((sprite_brightness, sprite_brightness, sprite_brightness, 255))
                    scaled_sprite.blit(dark_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    
                    rect_width = Config.WIDTH / Config.NUM_RAYS
                    start_ray = int(left_x / rect_width)
                    end_ray = int((left_x + sprite_screen_width) / rect_width)
                    
                    if start_ray < 0:
                        start_ray = 0
                    if end_ray > Config.NUM_RAYS:
                        end_ray = Config.NUM_RAYS
                        
                    for ray in range(start_ray, end_ray):
                        if dist < z_buffer[ray]:
                            sprite_slice_x = int((ray * rect_width - left_x) * (raw_img.get_width() / sprite_screen_width))
                            if 0 <= sprite_slice_x < raw_img.get_width():
                                self.screen.blit(scaled_sprite, 
                                            (ray * rect_width, top_y), 
                                            (sprite_slice_x * (sprite_screen_width / raw_img.get_width()), 0, rect_width, sprite_screen_height))
                else:
                    rect_width = Config.WIDTH / Config.NUM_RAYS
                    start_ray = int(left_x / rect_width)
                    end_ray = int((left_x + sprite_screen_width) / rect_width)
                    
                    if e.type == "npc":
                        color = (sprite_brightness, 0, 0)
                    else:
                        color = (sprite_brightness, sprite_brightness, 0) 
                    
                    if start_ray < 0:
                        start_ray = 0
                    if end_ray + 1 > Config.NUM_RAYS:
                        end_limit = Config.NUM_RAYS
                    else:
                        end_limit = end_ray + 1
                        
                    for ray in range(start_ray, end_limit):
                        if dist < z_buffer[ray]:
                            pygame.draw.rect(self.screen, color, (ray * rect_width, top_y, rect_width, sprite_screen_height))

    def draw_minimap(self):
        map_width = Config.MAP_SIZE * Config.MINIMAP_TILE
        map_height = Config.MAP_SIZE * Config.MINIMAP_TILE
        s = pygame.Surface((map_width, map_height))
        s.set_alpha(150)
        s.fill((0, 0, 0))
        self.screen.blit(s, (0, 0))

        for row in range(Config.MAP_SIZE):
            for col in range(Config.MAP_SIZE):
                cell = self.maze.grid[row][col]
                rect = (col * Config.MINIMAP_TILE, row * Config.MINIMAP_TILE, Config.MINIMAP_TILE, Config.MINIMAP_TILE)
                if cell == '1': 
                    pygame.draw.rect(self.screen, (150, 150, 150), rect)
                elif cell == '2': 
                    pygame.draw.rect(self.screen, (0, 255, 0), rect)
                
        all_entities = []
        for t in self.treasures:
            all_entities.append(t)
            
        if self.ghost_disabled_timer <= 0:
            all_entities.append(self.npc)
            
        for e in all_entities:
            px = e.x * Config.MINIMAP_SCALE
            py = e.y * Config.MINIMAP_SCALE
            if e.type == "npc":
                pygame.draw.rect(self.screen, (255, 0, 0), (px - 4, py - 4, 8, 8))
            elif e.type == "treasure":
                pygame.draw.rect(self.screen, (150, 150, 0), (px - 3, py - 3, 6, 6))

        px = self.player.x * Config.MINIMAP_SCALE
        py = self.player.y * Config.MINIMAP_SCALE
        pygame.draw.circle(self.screen, (0, 200, 255), (int(px), int(py)), 4) 

        line_length = 15
        line_x = px + math.cos(self.player.angle) * line_length
        line_y = py + math.sin(self.player.angle) * line_length
        pygame.draw.line(self.screen, (0, 200, 255), (px, py), (line_x, line_y), 2)

    def draw(self):
        if self.game_state == "TITLE":
            if self.assets.has_cover:
                self.screen.blit(self.assets.cover_img, (0, 0))
            else:
                self.screen.fill((0, 0, 0))
                title_txt = self.assets.font_large.render("GAME TITLE (Missing '封面.png')", True, (255, 255, 255))
                press_txt = self.assets.font_small.render("Press ENTER to continue", True, (200, 200, 200))
                self.screen.blit(title_txt, (Config.WIDTH//2 - title_txt.get_width()//2, Config.HEIGHT//2 - 50))
                self.screen.blit(press_txt, (Config.WIDTH//2 - press_txt.get_width()//2, Config.HEIGHT//2 + 50))
                
        elif self.game_state == "INTRO":
            if self.assets.has_intro:
                self.screen.blit(self.assets.intro_img, (0, 0))
            else:
                self.screen.fill((0, 0, 0))
                intro_txt = self.assets.font_large.render("GAME INTRO (Missing '介紹.png')", True, (255, 255, 255))
                press_txt = self.assets.font_small.render("Press ENTER to start playing", True, (200, 200, 200))
                self.screen.blit(intro_txt, (Config.WIDTH//2 - intro_txt.get_width()//2, Config.HEIGHT//2 - 50))
                self.screen.blit(press_txt, (Config.WIDTH//2 - press_txt.get_width()//2, Config.HEIGHT//2 + 50))

        elif self.game_state == "PLAYING" or self.game_state == "FULL_MAP" or self.game_state == "EXIT_INPUT" or self.game_state == "GAME_OVER" or self.game_state == "QUIZ":
            self.draw_3d_scene()
            
            if self.treasure_hint_timer > 0 and len(self.treasures) > 0 and self.game_state != "FULL_MAP" and self.game_state != "GAME_OVER" and self.game_state != "QUIZ":
                # 學生寫法：找尋最近寶物的基礎迴圈
                nearest_t = None
                min_dist = 999999
                for t in self.treasures:
                    dist = math.sqrt((t.x - self.player.x)**2 + (t.y - self.player.y)**2)
                    if dist < min_dist:
                        min_dist = dist
                        nearest_t = t
                        
                if nearest_t != None:
                    dx = nearest_t.x - self.player.x
                    dy = nearest_t.y - self.player.y
                    angle_to_t = math.atan2(dy, dx)
                    rel_angle = angle_to_t - self.player.angle
                    
                    cx = Config.WIDTH // 2
                    cy = 80
                    pygame.draw.circle(self.screen, (40, 40, 40), (cx, cy), 35)
                    pygame.draw.circle(self.screen, (0, 255, 255), (cx, cy), 35, 2)
                    
                    ax = cx + math.cos(rel_angle) * 25
                    ay = cy + math.sin(rel_angle) * 25
                    pygame.draw.line(self.screen, (0, 255, 255), (cx, cy), (ax, ay), 4)
                    pygame.draw.circle(self.screen, (255, 255, 0), (int(ax), int(ay)), 6)
                    
                    sec_left = int(self.treasure_hint_timer / 1000)
                    hint_txt = self.assets.font_small.render("Radar: " + str(sec_left) + "s", True, (0, 255, 255))
                    self.screen.blit(hint_txt, (cx - hint_txt.get_width()//2, cy + 40))

            if self.warning_pulse > 0 and (self.game_state == "PLAYING" or self.game_state == "FULL_MAP" or self.game_state == "EXIT_INPUT" or self.game_state == "QUIZ"):
                pulse_alpha = int(75 * math.sin(self.warning_pulse) + 75)
                red_overlay = pygame.Surface((Config.WIDTH, Config.HEIGHT))
                red_overlay.set_alpha(pulse_alpha)
                red_overlay.fill((180, 0, 0)) 
                self.screen.blit(red_overlay, (0, 0))

            if self.game_state != "FULL_MAP" and self.game_state != "GAME_OVER" and self.game_state != "QUIZ" and self.show_minimap: 
                self.draw_minimap()

            total_seconds = self.time_accumulator // 1000
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            
            # 使用基本的字串轉換，較少使用 f-string 等進階語法
            timer_str = str(minutes).zfill(2) + ":" + str(seconds).zfill(2)
            timer_text = self.assets.font_small.render(timer_str, True, (150, 150, 150))
            self.screen.blit(timer_text, (Config.WIDTH - timer_text.get_width() - 20, 20))
            
            progress_text = self.assets.font_small.render("Fragments: " + str(self.treasures_collected) + "/4", True, (255, 215, 0))
            self.screen.blit(progress_text, (Config.WIDTH - 200, 60))

            effect_y = 100
            if self.player_speed_timer > 0:
                if self.player.speed > 3.0:
                    msg = "Speed x4.0"
                    color = (0, 255, 255)
                else:
                    msg = "Speed x1.6"
                    color = (255, 50, 50)
                    
                eff_txt = self.assets.font_small.render(msg + " (" + str(int(self.player_speed_timer/1000)) + "s)", True, color)
                self.screen.blit(eff_txt, (Config.WIDTH - 250, effect_y))
                effect_y += 35
                
            if self.ghost_disabled_timer > 0:
                eff_txt = self.assets.font_small.render("Ghost Banished (" + str(int(self.ghost_disabled_timer/1000)) + "s)", True, (0, 255, 255))
                self.screen.blit(eff_txt, (Config.WIDTH - 250, effect_y))
                effect_y += 35
                
            if self.ghost_enraged_timer > 0:
                eff_txt = self.assets.font_small.render("Ghost Enraged (" + str(int(self.ghost_enraged_timer/1000)) + "s)", True, (255, 50, 50))
                self.screen.blit(eff_txt, (Config.WIDTH - 250, effect_y))
                effect_y += 35

            if self.popup_timer > 0:
                self.popup_timer -= 1
                msg_surface = self.assets.font_medium.render(self.popup_msg, True, self.popup_color)
                bg_rect = pygame.Surface((msg_surface.get_width() + 20, msg_surface.get_height() + 10))
                bg_rect.set_alpha(150)
                bg_rect.fill((0, 0, 0))
                msg_x = Config.WIDTH//2 - msg_surface.get_width()//2
                msg_y = 150
                self.screen.blit(bg_rect, (msg_x - 10, msg_y - 5))
                self.screen.blit(msg_surface, (msg_x, msg_y))

            if self.game_state == "QUIZ":
                overlay = pygame.Surface((Config.WIDTH, Config.HEIGHT))
                overlay.set_alpha(200)
                overlay.fill((0, 0, 0))
                self.screen.blit(overlay, (0, 0))
                
                q_img = self.active_question["image"] 
                title = self.assets.font_large.render("SOLVE TO COLLECT", True, (255, 215, 0))
                self.screen.blit(title, (Config.WIDTH//2 - title.get_width()//2, 40))
                
                img_x = Config.WIDTH // 2 - q_img.get_width() // 2
                img_y = Config.HEIGHT // 2 - q_img.get_height() // 2 + 20
                self.screen.blit(q_img, (img_x, img_y))
                    
                instruction = self.assets.font_medium.render("Press A, B, C, or D to answer", True, (100, 200, 255))
                self.screen.blit(instruction, (Config.WIDTH//2 - instruction.get_width()//2, Config.HEIGHT - 70))

            elif self.game_state == "EXIT_INPUT":
                overlay = pygame.Surface((Config.WIDTH, Config.HEIGHT))
                overlay.set_alpha(180)
                overlay.fill((0, 0, 0))
                self.screen.blit(overlay, (0, 0))
                
                title = self.assets.font_large.render("EXIT LOCKED", True, (255, 0, 0))
                self.screen.blit(title, (Config.WIDTH//2 - title.get_width()//2, 100))
                
                if self.password_lockout_timer > 0:
                    lock_sec = int(self.password_lockout_timer / 1000) + 1
                    prompt = self.assets.font_medium.render("SYSTEM LOCKED: " + str(lock_sec) + "s REMAINING", True, (255, 50, 50))
                    self.screen.blit(prompt, (Config.WIDTH//2 - prompt.get_width()//2, 250))
                else:
                    prompt = self.assets.font_medium.render("Enter 4-letter sequence to unlock:", True, (255, 255, 255))
                    self.screen.blit(prompt, (Config.WIDTH//2 - prompt.get_width()//2, 200))
                    
                    # 字串組合
                    display_pwd = self.typed_password
                    for _ in range(4 - len(self.typed_password)):
                        display_pwd += "_"
                        
                    pwd_text = self.assets.font_large.render(display_pwd, True, (0, 255, 0))
                    self.screen.blit(pwd_text, (Config.WIDTH//2 - pwd_text.get_width()//2, 300))
                    
                    if self.wrong_password_timer > 0:
                        self.wrong_password_timer -= 1
                        err_text = self.assets.font_small.render("INCORRECT SEQUENCE (" + str(self.password_strikes) + "/3)", True, (255, 0, 0))
                        self.screen.blit(err_text, (Config.WIDTH//2 - err_text.get_width()//2, 400))
                    
                inst = self.assets.font_small.render("Press ENTER to submit | ESC to close", True, (150, 150, 150))
                self.screen.blit(inst, (Config.WIDTH//2 - inst.get_width()//2, Config.HEIGHT - 100))

            elif self.game_state == "FULL_MAP":
                overlay = pygame.Surface((Config.WIDTH, Config.HEIGHT))
                overlay.set_alpha(180) 
                overlay.fill((0, 0, 0))
                self.screen.blit(overlay, (0, 0))

                if Config.WIDTH < Config.HEIGHT:
                    full_map_size = Config.WIDTH * 0.8
                else:
                    full_map_size = Config.HEIGHT * 0.8
                    
                full_tile = full_map_size / Config.MAP_SIZE
                offset_x = (Config.WIDTH - full_map_size) / 2
                offset_y = (Config.HEIGHT - full_map_size) / 2
                
                map_bg = pygame.Surface((full_map_size, full_map_size))
                map_bg.set_alpha(150)
                map_bg.fill((0, 0, 0))
                self.screen.blit(map_bg, (offset_x, offset_y))

                for row in range(Config.MAP_SIZE):
                    for col in range(Config.MAP_SIZE):
                        cell = self.maze.grid[row][col] 
                        rect = (offset_x + col * full_tile, offset_y + row * full_tile, full_tile, full_tile)
                        if cell == '1': 
                            pygame.draw.rect(self.screen, (150, 150, 150), rect)
                        elif cell == '2': 
                            pygame.draw.rect(self.screen, (0, 255, 0), rect)
                
                for t in self.treasures:
                    px = offset_x + (t.x / Config.TILE_SIZE) * full_tile
                    py = offset_y + (t.y / Config.TILE_SIZE) * full_tile
                    pygame.draw.rect(self.screen, (150, 150, 0), (px - 4, py - 4, 8, 8))

                px = offset_x + (self.player.x / Config.TILE_SIZE) * full_tile
                py = offset_y + (self.player.y / Config.TILE_SIZE) * full_tile
                pygame.draw.circle(self.screen, (0, 200, 255), (int(px), int(py)), full_tile * 0.3)
                
                line_len = full_tile * 1.5
                lx = px + math.cos(self.player.angle) * line_len
                ly = py + math.sin(self.player.angle) * line_len
                
                line_width = int(full_tile * 0.05)
                if line_width < 2:
                    line_width = 2
                    
                pygame.draw.line(self.screen, (0, 200, 255), (px, py), (lx, ly), line_width)
                
                title_text = self.assets.font_large.render("FULL MAP", True, (255, 255, 255))
                self.screen.blit(title_text, (Config.WIDTH//2 - title_text.get_width()//2, 30))
                close_text = self.assets.font_small.render("Press 'M' to close map", True, (200, 200, 200))
                self.screen.blit(close_text, (Config.WIDTH//2 - close_text.get_width()//2, Config.HEIGHT - 50))

            elif self.game_state == "GAME_OVER":
                if self.assets.has_jumpscare:
                    self.screen.blit(self.assets.jumpscare_img, (0, 0))
                else:
                    overlay = pygame.Surface((Config.WIDTH, Config.HEIGHT))
                    overlay.set_alpha(150)
                    overlay.fill((100, 0, 0)) 
                    self.screen.blit(overlay, (0, 0))
                    
                    dead_text = self.assets.font_large.render("YOU DIED! (Missing '嚇人.png')", True, (255, 0, 0)) 
                    self.screen.blit(dead_text, (Config.WIDTH//2 - dead_text.get_width()//2, Config.HEIGHT//2 - 50))

        elif self.game_state == "WON":
            self.screen.fill((0, 0, 0)) 
            
            if self.assets.has_win_video and not self.video_ended:
                if self.current_win_frame:
                    frame_surf = pygame.transform.scale(self.current_win_frame, (Config.WIDTH, Config.HEIGHT))
                    self.screen.blit(frame_surf, (0, 0))
            else:
                win_text = self.assets.font_large.render("YOU ESCAPED!", True, (100, 0, 0)) 
                total_seconds = self.time_accumulator // 1000
                minutes = total_seconds // 60
                seconds = total_seconds % 60
                
                time_str = str(minutes).zfill(2) + ":" + str(seconds).zfill(2)
                time_text = self.assets.font_small.render("Clear Time: " + time_str, True, (150, 150, 150))
                restart_text = self.assets.font_small.render("Press SPACE to return to Title", True, (100, 100, 100))
                
                self.screen.blit(win_text, (Config.WIDTH//2 - win_text.get_width()//2, Config.HEIGHT//2 - 80))
                self.screen.blit(time_text, (Config.WIDTH//2 - time_text.get_width()//2, Config.HEIGHT//2))
                self.screen.blit(restart_text, (Config.WIDTH//2 - restart_text.get_width()//2, Config.HEIGHT//2 + 70))

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60)
            running = self.handle_events()
            if running:
                self.update(dt)
                self.draw()
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = GameEngine()
    game.run()