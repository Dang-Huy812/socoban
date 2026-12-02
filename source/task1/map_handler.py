class State:
    def __init__(self, agent_pos, boxes_pos):
        self.agent_pos = agent_pos # Tuple (x, y)
        self.boxes_pos = frozenset(boxes_pos) # frozenset các Tuple (x, y)

    def __eq__(self, other):
        return isinstance(other, State) and self.agent_pos == other.agent_pos and self.boxes_pos == other.boxes_pos

    def __hash__(self):
        return hash((self.agent_pos, self.boxes_pos))

    def __lt__(self, other):
        return False

class GameMap:
    def __init__(self, filepath):
        self.walls = set()
        self.targets = set()
        self.initial_agent = None
        self.initial_boxes = set()
        self.width = 0
        self.height = 0
        self.load_map(filepath)

    def load_map(self, filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = [line.rstrip('\r\n') for line in f.readlines()]
        
        self.height = len(lines)
        for y, line in enumerate(lines):
            self.width = max(self.width, len(line))
            for x, char in enumerate(line):
                if char == '%':
                    self.walls.add((x, y))
                elif char == 'A':
                    if self.initial_agent is not None:
                        raise ValueError(f"Duplicate agent 'A' at line {y + 1}, column {x + 1} in {filepath}")
                    self.initial_agent = (x, y)
                elif char == 'B':
                    self.initial_boxes.add((x, y))
                elif char == 'D':
                    self.targets.add((x, y))
                elif char == 'C':
                    self.initial_boxes.add((x, y))
                    self.targets.add((x, y))
                elif char != ' ':
                    raise ValueError(
                        f"Invalid map character {char!r} at line {y + 1}, column {x + 1} in {filepath}"
                    )
        if self.initial_agent is None:
            raise ValueError(f"Map {filepath} is missing initial agent 'A'")
        # Treat coordinates outside the declared map rectangle as walls so
        # search spaces stay finite even when an input omits a border row.
        for x in range(-1, self.width + 1):
            self.walls.add((x, -1))
            self.walls.add((x, self.height))
        for y in range(-1, self.height + 1):
            self.walls.add((-1, y))
            self.walls.add((self.width, y))

    def get_initial_state(self):
        return State(self.initial_agent, self.initial_boxes)

    def is_goal(self, state):
        return state.boxes_pos <= self.targets
