import pygame
import sys
import time
import threading
from pathlib import Path
from map_handler import GameMap, State
from algorithms import a_star_search, ucs_search, get_successors
from competitive import resolve_turn, score_boxes, winner
import agent1
import agent2

TILE_SIZE = 40
ROOT = Path(__file__).resolve().parent
COLORS = {
    'wall': (80, 80, 80),
    'floor': (230, 230, 230),
    'agent1': (30, 144, 255), # Xanh dương
    'agent2': (255, 69, 0),# Đỏ cam
    'box_neutral': (160, 82, 45),
    'box_agent1': (0, 191, 255), # Hộp do Agent 1 chiếm giữ
    'box_agent2': (255, 140, 0), # Hộp do Agent 2 chiếm giữ[cite: 4]
    'target': (220, 20, 60),
    'text': (20, 20, 20)
}

class SokobanGUI:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((900, 650))
        pygame.display.set_caption("Sokoban AI - Midterm Project")
        self.font = pygame.font.SysFont("arial", 22)
        self.mode = "SINGLE" # "SINGLE" hoặc "COMPETITIVE"
        self.algo = "A*" # "A*" hoặc "UCS"
        self.steps_input = "100"
        self.steps_input_editing = False
        self.search_generation = 0
        self.search_result = None
        self.search_status = ""
        
        self.load_single_mode()

    def load_single_mode(self):
        self.mode = "SINGLE"
        self.game_map = GameMap(ROOT / "maps" / "example_map.txt")
        self.current_state = self.game_map.get_initial_state()
        self.search_generation += 1
        generation = self.search_generation
        selected_map, selected_algo = self.game_map, self.algo
        self.actions = None
        self.state_history = [self.current_state]
        self.action_index = 0
        self.paused = False
        self.search_status = "dang tim loi giai..."
        self.search_result = None

        def solve():
            search = a_star_search if selected_algo == "A*" else ucs_search
            actions, cost, *_ = search(selected_map)
            history = [selected_map.get_initial_state()]
            state = history[0]
            for action in actions or []:
                state = next(nxt for name, nxt in get_successors(state, selected_map.walls)
                             if name == action)
                history.append(state)
            if self.search_generation == generation:
                self.search_result = (generation, actions, cost, history)

        threading.Thread(target=solve, daemon=True).start()

    def collect_search_result(self):
        result = self.search_result
        if result is None or result[0] != self.search_generation:
            return
        _, actions, cost, history = result
        self.actions = actions or []
        self.state_history = history
        self.search_status = (f"hoan tat chi phi {cost}" if actions is not None
                              else "khong tim thay loi giai")
        self.search_result = None

    def load_competitive_mode(self):
        self.mode = "COMPETITIVE"
        self.steps_input_editing = False
        agent1.position_history.clear()
        agent2.position_history.clear()
        self.walls = set()
        self.targets = set()
        self.boxes = set()
        self.a1_pos = (1, 1)
        self.a2_pos = (13, 1)
        self.n_steps = max(1, int(self.steps_input or "100"))
        self.current_step = 0
        self.a1_score = 0
        self.a2_score = 0
        
        # Đọc map competitive
        with (ROOT / "maps" / "competitive_map.txt").open("r", encoding="utf-8") as f:
            lines = [l.rstrip('\r\n') for l in f.readlines()]
        for y, line in enumerate(lines):
            for x, char in enumerate(line):
                if char == '%': self.walls.add((x, y))
                elif char == '1': self.a1_pos = (x, y)
                elif char == '2': self.a2_pos = (x, y)
                elif char == 'B': self.boxes.add((x, y))
                elif char == 'D': self.targets.add((x, y))
                elif char != ' ':
                    raise ValueError(f"Invalid map character {char!r} at line {y + 1}, column {x + 1}")
                
        self.boxes_owner = {b: None for b in self.boxes}

    def update_competitive_step(self):
        if self.current_step >= self.n_steps:
            return

        # Gọi 2 Agents chạy đồng thời (Time limit 1000ms)[cite: 4]
        act1 = agent1.get_action(self.a1_pos, self.a2_pos, self.boxes, self.targets, self.walls)
        act2 = agent2.get_action(self.a2_pos, self.a1_pos, self.boxes, self.targets, self.walls)
        
        self.a1_pos, self.a2_pos, self.boxes, self.boxes_owner = resolve_turn(
            self.a1_pos, self.a2_pos, act1, act2, self.boxes, self.walls, self.boxes_owner)

        # Tính điểm
        self.a1_score, self.a2_score = score_boxes(self.boxes, self.targets, self.boxes_owner)
        self.current_step += 1

    def draw(self):
        self.screen.fill(COLORS['floor'])
        
        if self.mode == "SINGLE":
            # Vẽ Tường & Đích
            for w in self.game_map.walls:
                pygame.draw.rect(self.screen, COLORS['wall'], (w[0]*TILE_SIZE, w[1]*TILE_SIZE, TILE_SIZE, TILE_SIZE))
            for t in self.game_map.targets:
                pygame.draw.circle(self.screen, COLORS['target'], (t[0]*TILE_SIZE + 20, t[1]*TILE_SIZE + 20), 8)
                
            # Vẽ Hộp & Agent
            st = self.state_history[self.action_index]
            for b in st.boxes_pos:
                pygame.draw.rect(self.screen, COLORS['box_neutral'], (b[0]*TILE_SIZE + 4, b[1]*TILE_SIZE + 4, 32, 32))
            ap = st.agent_pos
            pygame.draw.circle(self.screen, COLORS['agent1'], (ap[0]*TILE_SIZE + 20, ap[1]*TILE_SIZE + 20), 16)
            
            # UI Info
            action_count = "dang tinh" if self.actions is None else str(len(self.actions))
            playback = " | da hoan thanh" if self.actions and self.action_index == len(self.actions) else ""
            txt = self.font.render(f"don agent | {self.algo} | Actions: {self.action_index}/{action_count} | {self.search_status}{playback}", True, COLORS['text'])
            ctrl = self.font.render("Space: Pause | Left/Right: Step | 1: UCS | 2: A* | M: Switch", True, COLORS['text'])
            self.screen.blit(txt, (10, 580))
            self.screen.blit(ctrl, (10, 610))
            if self.paused:
                self.screen.blit(self.font.render("PAUSED", True, (255, 0, 0)), (400, 10))

        else: # COMPETITIVE
            for w in self.walls:
                pygame.draw.rect(self.screen, COLORS['wall'], (w[0]*TILE_SIZE, w[1]*TILE_SIZE, TILE_SIZE, TILE_SIZE))
            for t in self.targets:
                pygame.draw.circle(self.screen, COLORS['target'], (t[0]*TILE_SIZE + 20, t[1]*TILE_SIZE + 20), 8)
                
            for b in self.boxes:
                owner = self.boxes_owner.get(b)
                color = COLORS['box_agent1'] if owner == 1 else (COLORS['box_agent2'] if owner == 2 else COLORS['box_neutral'])
                pygame.draw.rect(self.screen, color, (b[0]*TILE_SIZE + 4, b[1]*TILE_SIZE + 4, 32, 32))
                
            pygame.draw.circle(self.screen, COLORS['agent1'], (self.a1_pos[0]*TILE_SIZE + 20, self.a1_pos[1]*TILE_SIZE + 20), 16)
            pygame.draw.circle(self.screen, COLORS['agent2'], (self.a2_pos[0]*TILE_SIZE + 20, self.a2_pos[1]*TILE_SIZE + 20), 16)

            txt = self.font.render(f"Mode: 2-Agent Competitive | Step: {self.current_step}/{self.n_steps} | Agent 1 (Blue): {self.a1_score} vs Agent 2 (Orange): {self.a2_score}", True, COLORS['text'])
            result = ""
            if self.current_step >= self.n_steps:
                winner_id = winner((self.a1_score, self.a2_score))
                result = " | Hoa" if winner_id == 0 else f" | Agent {winner_id} thang"
            shown_n = self.steps_input or str(self.n_steps)
            ctrl = self.font.render(f"Right: Next | M: Switch | nhap n roi Enter: {shown_n}{result}", True, COLORS['text'])
            self.screen.blit(txt, (10, 580))
            self.screen.blit(ctrl, (10, 610))

        pygame.display.flip()

    def run(self):
        running = True
        clock = pygame.time.Clock()
        autoplay_elapsed = 0
        while running:
            elapsed_ms = clock.tick(60)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE and self.mode == "SINGLE":
                        self.paused = not self.paused
                    elif event.key == pygame.K_RIGHT:
                        if self.mode == "SINGLE":
                            if self.actions is not None and self.action_index < len(self.actions): self.action_index += 1
                        elif self.mode == "COMPETITIVE":
                            self.update_competitive_step()
                    elif event.key == pygame.K_LEFT and self.mode == "SINGLE":
                        if self.action_index > 0: self.action_index -= 1
                    elif event.key == pygame.K_1 and self.mode == "SINGLE":
                        self.algo = "UCS"; self.load_single_mode()
                    elif event.key == pygame.K_2 and self.mode == "SINGLE":
                        self.algo = "A*"; self.load_single_mode()
                    elif event.key == pygame.K_m:
                        if self.mode == "SINGLE": self.load_competitive_mode()
                        else: self.load_single_mode()
                    elif self.mode == "COMPETITIVE":
                        if event.key == pygame.K_RETURN:
                            if self.steps_input:
                                self.n_steps = max(1, int(self.steps_input))
                                self.current_step = 0
                                self.a1_score = self.a2_score = 0
                            self.steps_input_editing = False
                        elif event.unicode.isdigit() and self.current_step == 0:
                            if not self.steps_input_editing:
                                self.steps_input = ""
                            self.steps_input = (self.steps_input + event.unicode)[-5:]
                            self.steps_input_editing = True

            self.collect_search_result()
            if self.mode == "SINGLE" and not self.paused and self.actions is not None:
                autoplay_elapsed += elapsed_ms
                if autoplay_elapsed >= 250 and self.action_index < len(self.actions):
                    self.action_index += 1
                    autoplay_elapsed = 0
            self.draw()
        pygame.quit()

if __name__ == "__main__":
    game = SokobanGUI()
    game.run()
