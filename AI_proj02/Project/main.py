import os
import sys
import time
import traceback
import pygame
import pygame_gui
from myCSP.mycsp import *
from sudoku import *
from exceptions import StopAlgorithmException

# Constants
WIDTH, HEIGHT = 880, 590
HEADER_HEIGHT = 54
GRID_X, GRID_Y = 24, 72
GRID_WIDTH, GRID_HEIGHT = 450, 450
GRID_SIZE = 9
CELL_SIZE = GRID_WIDTH // GRID_SIZE

PANEL_X = 496
PANEL_Y = 72
PANEL_WIDTH = 360
PANEL_HEIGHT = 498

DEFAULT_MAX_STEPS = 10000

# Timing used while solving in "Instant" mode (seconds)
EVENT_POLL_INTERVAL = 0.05
INSTANT_FRAME_INTERVAL = 0.25

# Speed slider range
MAX_STEP_DELAY = 0.5   # delay per step at the far left (seconds)
MIN_STEP_DELAY = 0.001  # delay per step just before Instant
INSTANT_SPEED = 98      # slider values from here up are Instant

# Color Palette
BACKGROUND = (15, 23, 42)
HEADER_BG = (22, 31, 50)
PANEL_BG = (24, 33, 52)
PANEL_BORDER = (51, 65, 85)
CELL_COLOR = (30, 41, 59)
CLUE_CELL_COLOR = (38, 50, 72)
HOVER_LINE_COLOR = (40, 54, 78)
HOVER_CELL_COLOR = (51, 68, 98)
GRID_COLOR = (55, 65, 81)
GRID_ACCENT = (129, 140, 248)
WHITE = (241, 245, 249)
BLACK = (17, 24, 39)
ORANGE = (251, 146, 60)
BLUE = (56, 189, 248)
GREEN = (52, 211, 153)
RED = (251, 113, 133)
GRAY = (148, 163, 184)
LIGHT_GRAY = (75, 85, 99)
MUTED_TEXT = (148, 163, 184)


class SudokuGUI:
    """
    A graphical user interface (GUI) for solving Sudoku puzzles using Constraint Satisfaction Problem (CSP) techniques.

    This class integrates Pygame and Pygame GUI elements to provide an interactive way to load, visualize,
    and solve Sudoku puzzles using different CSP strategies.
    """

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Sudoku CSP")
        self.clock = pygame.time.Clock()
        self.manager = pygame_gui.UIManager((WIDTH, HEIGHT))

        # Fonts
        self.font = pygame.font.Font(None, 42)
        self.small_font = pygame.font.Font(None, 16)
        self.prompt_font = pygame.font.Font(None, 28)
        self.title_font = pygame.font.Font(None, 28)
        self.section_font = pygame.font.Font(None, 20)
        self.info_font = pygame.font.Font(None, 20)
        self.notice_font = pygame.font.Font(None, 18)
        self.badge_font = pygame.font.Font(None, 20)

        self.conflicts = set()
        self.pending_restore = None
        self.failure_dialog = None
        self.file_dialog = None

        # Solver state
        self.layout_path = "layouts/Peaceful.sudoku"
        self.has_loaded_puzzle = False
        self.is_solving = False
        self.is_paused = False
        self.stop_requested = False
        self.running = True
        self.hovered_cell = None
        self.last_refresh_time = 0.0
        self.last_event_time = 0.0
        self.domain_digit_cache = {}

        self.status_text = "No Puzzle"
        self.status_color = GRAY

        if os.path.exists("theme.json"):
            self.manager.get_theme().load_theme("theme.json")

        self.create_ui_elements()
        self.update_control_states()

    def show_message(self, title, message):
        return pygame_gui.windows.UIMessageWindow(
            rect=pygame.Rect((WIDTH - 360) // 2, (HEIGHT - 200) // 2, 360, 200),
            html_message=message,
            manager=self.manager,
            window_title=title,
        )

    def initialize_domains(self):
        """Initialize domains for all empty cells."""
        puzzle = self.board.layout_board
        self.board.remaining_domains = [
        [
            {puzzle[row][col]} if puzzle[row][col] != 0 else set(range(1, 10))
            for col in range(9)
        ]
        for row in range(9)
    ]

    def get_selection_list_rect(self, row, col):
        """Returns a rectangle for selection list placement inside the control panel."""
        inner_x = PANEL_X + 18
        col_w = 156
        gap = 12
        x = inner_x + col * (col_w + gap)
        y = 198 + row * 39
        return pygame.Rect(x, y, col_w, 33)

    def create_ui_elements(self):
        """Creates all UI elements such as buttons, selection lists, slider, and dropdowns."""
        inner_x = PANEL_X + 18
        col_w = 156
        gap = 12
        col2_x = inner_x + col_w + gap

        # Action Buttons
        self.solve_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(inner_x, 84, col_w, 38),
            text="Solve",
            manager=self.manager,
        )

        self.load_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(col2_x, 84, col_w, 38),
            text="Load",
            manager=self.manager,
        )

        self.pause_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(inner_x, 128, col_w * 2 + gap, 34),
            text="Pause",
            manager=self.manager,
        )

        # Solver & Heuristic Checkboxes (UISelectionList)
        self.dfs_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(0, 0),
            item_list=["Plain DFS"],
            manager=self.manager,
        )

        self.unary_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(0, 1),
            item_list=["Unary Checker"],
            manager=self.manager,
        )

        self.fc_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(1, 0),
            item_list=["Forward Checking"],
            manager=self.manager,
        )

        self.arc_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(1, 1),
            item_list=["Arc Consistency"],
            manager=self.manager,
        )

        self.mrv_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(2, 0),
            item_list=["MRV"],
            manager=self.manager,
        )

        self.degree_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(2, 1),
            item_list=["Degree Heuristic"],
            manager=self.manager,
        )

        self.lcv_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(3, 0),
            item_list=["LCV"],
            manager=self.manager,
        )

        self.local_search_checkbox = pygame_gui.elements.UISelectionList(
            relative_rect=self.get_selection_list_rect(3, 1),
            item_list=["Local Search"],
            manager=self.manager,
        )

        # Keep ordered mapping for clearing/enabling CSP options
        self.csp_checkbox_items = [
            (self.dfs_checkbox, "Plain DFS"),
            (self.unary_checkbox, "Unary Checker"),
            (self.fc_checkbox, "Forward Checking"),
            (self.arc_checkbox, "Arc Consistency"),
            (self.mrv_checkbox, "MRV"),
            (self.degree_checkbox, "Degree Heuristic"),
            (self.lcv_checkbox, "LCV"),
        ]
        self.csp_checkboxes = [cb for cb, _ in self.csp_checkbox_items]

        # Visualization Speed Slider
        self.speed_slider = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(inner_x, 386, col_w * 2 + gap, 22),
            start_value=85,
            value_range=(0, 100),
            manager=self.manager,
        )

        # Local Search Controls
        self.var_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(inner_x, 447, col_w, 20),
            text="Var Selection Policy",
            manager=self.manager,
        )

        self.tie_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(col2_x, 447, col_w, 20),
            text="Tie Breaking Policy",
            manager=self.manager,
        )

        self.var_sel_dropdown = pygame_gui.elements.UIDropDownMenu(
            options_list=["random", "max_conflicts"],
            starting_option="random",
            relative_rect=pygame.Rect(inner_x, 467, col_w, 30),
            manager=self.manager,
        )

        self.tie_break_dropdown = pygame_gui.elements.UIDropDownMenu(
            options_list=["random", "first", "More Reducing Conflicts"],
            starting_option="random",
            relative_rect=pygame.Rect(col2_x, 467, col_w, 30),
            manager=self.manager,
        )

        self.rw_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(inner_x, 505, col_w, 20),
            text="Random Walk (0 - 1)",
            manager=self.manager,
        )

        self.rw_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(inner_x, 525, col_w, 28),
            manager=self.manager,
        )
        self.rw_entry.set_text("0.0")

        self.max_steps_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(col2_x, 505, col_w, 20),
            text="Max Steps",
            manager=self.manager,
        )

        self.max_steps_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(col2_x, 525, col_w, 28),
            manager=self.manager,
        )
        self.max_steps_entry.set_allowed_characters("numbers")
        self.max_steps_entry.set_text_length_limit(9)
        self.max_steps_entry.set_text(str(DEFAULT_MAX_STEPS))

    def _read_max_steps(self):
        """Returns the user's max_steps, falling back to the default if empty or not positive."""
        try:
            max_steps = int(self.max_steps_entry.get_text().strip())
        except ValueError:
            max_steps = DEFAULT_MAX_STEPS
        if max_steps <= 0:
            max_steps = DEFAULT_MAX_STEPS
        self.max_steps_entry.set_text(str(max_steps))
        return max_steps

    def _is_local_search_selected(self):
        return self.local_search_checkbox.get_single_selection() is not None

    def _clear_csp_checkboxes(self):
        cleared = []
        for cb, label in self.csp_checkbox_items:
            if cb.get_single_selection() is not None:
                cleared.append(label)
                cb.set_item_list([label])
        return cleared

    def _handle_selection_change(self, ui_element, is_new_selection):
        """Enforces mutual exclusion between Local Search and CSP backtracking options."""
        if ui_element == self.local_search_checkbox:
            if is_new_selection:
                self._clear_csp_checkboxes()
            self.update_control_states()

        elif ui_element in self.csp_checkboxes and is_new_selection:
            if self._is_local_search_selected():
                self.local_search_checkbox.set_item_list(["Local Search"])
                self.update_control_states()

    def _get_dropdown_value(self, dropdown):
        opt = dropdown.selected_option
        return opt[0] if isinstance(opt, tuple) else opt

    def _get_step_delay_seconds(self):
        """Converts speed slider (0..100) into per-step delay in seconds."""
        speed = int(self.speed_slider.get_current_value())
        if speed >= INSTANT_SPEED:
            return 0.0
        ratio = speed / (INSTANT_SPEED - 1)
        return MAX_STEP_DELAY * (MIN_STEP_DELAY / MAX_STEP_DELAY) ** ratio

    def _get_speed_label(self):
        speed = int(self.speed_slider.get_current_value())
        if speed >= INSTANT_SPEED:
            return "Instant"
        if speed >= 75:
            return "Fast"
        if speed >= 50:
            return "Medium"
        if speed >= 25:
            return "Slow"
        return "Very Slow"

    def update_control_states(self):
        """Enables/disables controls cleanly based on solver state and selected algorithm mode."""
        local_search_controls = [
            self.var_label,
            self.tie_label,
            self.rw_label,
            self.var_sel_dropdown,
            self.tie_break_dropdown,
            self.rw_entry,
            self.max_steps_label,
            self.max_steps_entry,
        ]

        if self.is_solving:
            for ctrl in (
                [self.load_button, self.local_search_checkbox]
                + self.csp_checkboxes
                + local_search_controls
            ):
                if ctrl in (self.rw_entry, self.max_steps_entry) and ctrl.is_focused:
                    ctrl.unfocus()
                ctrl.disable()

            self.pause_button.enable()
            self.solve_button.enable()
            self.solve_button.set_text("Reset")
            return

        self.load_button.enable()
        self.local_search_checkbox.enable()
        self.pause_button.disable()
        self.pause_button.set_text("Pause")
        self.solve_button.enable()
        self.solve_button.set_text("Solve")

        local_search_active = self._is_local_search_selected()

        if local_search_active:
            for cb in self.csp_checkboxes:
                cb.disable()
            for ctrl in local_search_controls:
                ctrl.enable()
        else:
            for cb in self.csp_checkboxes:
                cb.enable()
            for entry in (self.rw_entry, self.max_steps_entry):
                if entry.is_focused:
                    entry.unfocus()
            for ctrl in local_search_controls:
                ctrl.disable()

    def set_status(self, text, color):
        self.status_text = text
        self.status_color = color

    def draw_header(self):
        """Draws the top header bar with title, loaded file badge, and current solver status."""
        pygame.draw.rect(self.screen, HEADER_BG, (0, 0, WIDTH, HEADER_HEIGHT))
        pygame.draw.line(self.screen, PANEL_BORDER, (0, HEADER_HEIGHT), (WIDTH, HEADER_HEIGHT), 1)

        title_surf = self.title_font.render("Sudoku CSP", True, WHITE)
        self.screen.blit(title_surf, (24, 16))

        if self.has_loaded_puzzle:
            puzzle_name = os.path.basename(self.layout_path)
            pill_color = BLUE
        else:
            puzzle_name = "No puzzle loaded"
            pill_color = GRAY

        puzzle_surf = self.badge_font.render(puzzle_name, True, pill_color)
        puzzle_rect = puzzle_surf.get_rect(midleft=(160, HEADER_HEIGHT // 2))
        bg_rect = puzzle_rect.inflate(16, 10)
        pygame.draw.rect(self.screen, CELL_COLOR, bg_rect, border_radius=6)
        pygame.draw.rect(self.screen, PANEL_BORDER, bg_rect, width=1, border_radius=6)
        self.screen.blit(puzzle_surf, puzzle_rect)

        status_surf = self.badge_font.render(self.status_text, True, self.status_color)
        status_rect = status_surf.get_rect(center=(WIDTH - 79, HEADER_HEIGHT // 2))
        pill_box = pygame.Rect(WIDTH - 134, 13, 110, 28)
        pygame.draw.rect(self.screen, CELL_COLOR, pill_box, border_radius=14)
        pygame.draw.rect(self.screen, self.status_color, pill_box, width=1, border_radius=14)
        self.screen.blit(status_surf, status_rect)

    def draw_panel_chrome(self):
        """Draws the right-hand control panel container, section headers, and active indicators."""
        panel_rect = pygame.Rect(PANEL_X, PANEL_Y, PANEL_WIDTH, PANEL_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_BG, panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, PANEL_BORDER, panel_rect, width=1, border_radius=10)

        local_search_active = self._is_local_search_selected()

        # Section 1: Solver & Heuristics
        pygame.draw.line(self.screen, PANEL_BORDER, (PANEL_X + 16, 169), (PANEL_X + PANEL_WIDTH - 16, 169), 1)
        sec1 = self.section_font.render("SOLVER & HEURISTICS", True, MUTED_TEXT)
        self.screen.blit(sec1, (PANEL_X + 18, 176))

        mode_label = "Local Search Only" if local_search_active else "CSP Mode"
        mode_color = ORANGE if local_search_active else BLUE
        mode_surf = self.notice_font.render(mode_label, True, mode_color)
        mode_rect = mode_surf.get_rect(topright=(PANEL_X + PANEL_WIDTH - 18, 177))
        self.screen.blit(mode_surf, mode_rect)

        # Active indicator bar next to selected checkboxes
        all_checkboxes = self.csp_checkboxes + [self.local_search_checkbox]
        for cb in all_checkboxes:
            is_selected = cb.get_single_selection() is not None
            rect = cb.relative_rect
            if is_selected:
                bar_color = ORANGE if cb == self.local_search_checkbox else GREEN
            elif local_search_active and cb != self.local_search_checkbox:
                bar_color = (45, 55, 72)
            else:
                bar_color = LIGHT_GRAY
            pygame.draw.rect(
                self.screen,
                bar_color,
                (rect.x - 5, rect.y + 5, 3, rect.height - 10),
                border_radius=2,
            )

        # Section 2: Animation Speed
        pygame.draw.line(self.screen, PANEL_BORDER, (PANEL_X + 16, 358), (PANEL_X + PANEL_WIDTH - 16, 358), 1)
        speed_title = self.section_font.render("ANIMATION SPEED", True, MUTED_TEXT)
        self.screen.blit(speed_title, (PANEL_X + 18, 366))

        speed_val = self.info_font.render(self._get_speed_label(), True, BLUE)
        speed_val_rect = speed_val.get_rect(topright=(PANEL_X + PANEL_WIDTH - 18, 365))
        self.screen.blit(speed_val, speed_val_rect)

        # Section 3: Local Search Options
        pygame.draw.line(self.screen, PANEL_BORDER, (PANEL_X + 16, 418), (PANEL_X + PANEL_WIDTH - 16, 418), 1)
        ls_title_color = WHITE if local_search_active else GRAY
        ls_title = self.section_font.render("LOCAL SEARCH OPTIONS", True, ls_title_color)
        self.screen.blit(ls_title, (PANEL_X + 18, 425))

        ls_state_text = "Active" if local_search_active else "Select Local Search"
        ls_state_color = GREEN if local_search_active else LIGHT_GRAY
        ls_state_surf = self.notice_font.render(ls_state_text, True, ls_state_color)
        ls_state_rect = ls_state_surf.get_rect(topright=(PANEL_X + PANEL_WIDTH - 18, 426))
        self.screen.blit(ls_state_surf, ls_state_rect)

    def draw_board_footer(self):
        """Draws the color legend and hovered cell inspector / shortcuts below the grid."""
        legend_y = GRID_Y + GRID_HEIGHT + 18
        items = [
            ("Clue", WHITE),
            ("Guess", BLUE),
            ("Answer", RED),
            ("Conflict", ORANGE),
            ("Single", GREEN),
        ]

        x = GRID_X
        for label, color in items:
            pygame.draw.circle(self.screen, color, (x + 5, legend_y + 7), 4)
            text = self.info_font.render(label, True, MUTED_TEXT)
            self.screen.blit(text, (x + 14, legend_y))
            x += text.get_width() + 30

        info_y = legend_y + 28
        info_text = "Shortcuts: Ctrl+O Load  |  Enter Solve  |  Space Pause  |  Esc Reset"

        if self.has_loaded_puzzle and self.hovered_cell is not None:
            r, c = self.hovered_cell
            board = self.get_candidate_board()
            val = board[r][c]
            if val != 0:
                kind = "Clue" if self.board.layout_board[r][c] != 0 else "Assigned"
                info_text = f"Cell R{r + 1}C{c + 1}  •  {kind}: {val}"
            else:
                dom = sorted(self.board.remaining_domains[r][c])
                dom_str = ", ".join(map(str, dom)) if dom else "Empty"
                info_text = f"Cell R{r + 1}C{c + 1}  •  Domain ({len(dom)}): {dom_str}"

        info_surf = self.info_font.render(info_text, True, GRAY)
        self.screen.blit(info_surf, (GRID_X, info_y))

    def draw_grid(self):
        """Draws the Sudoku grid with subtle clue tinting and hover highlights."""
        self.screen.fill(BACKGROUND)

        hovered_box = None
        if self.hovered_cell is not None and self.has_loaded_puzzle:
            hovered_box = (self.hovered_cell[0] // 3, self.hovered_cell[1] // 3)

        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                cell_rect = pygame.Rect(
                    GRID_X + col * CELL_SIZE,
                    GRID_Y + row * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )

                bg = CELL_COLOR
                if self.has_loaded_puzzle and self.board.layout_board[row][col] != 0:
                    bg = CLUE_CELL_COLOR

                if self.hovered_cell is not None and self.has_loaded_puzzle:
                    hr, hc = self.hovered_cell
                    if (row, col) == (hr, hc):
                        bg = HOVER_CELL_COLOR
                    elif row == hr or col == hc or (row // 3, col // 3) == hovered_box:
                        if bg == CELL_COLOR:
                            bg = HOVER_LINE_COLOR

                pygame.draw.rect(self.screen, bg, cell_rect)

        for i in range(GRID_SIZE + 1):
            thickness = 3 if i % 3 == 0 else 1
            color = GRID_ACCENT if i % 3 == 0 else GRID_COLOR

            pygame.draw.line(
                self.screen,
                color,
                (GRID_X, GRID_Y + i * CELL_SIZE),
                (GRID_X + GRID_WIDTH, GRID_Y + i * CELL_SIZE),
                thickness,
            )

            pygame.draw.line(
                self.screen,
                color,
                (GRID_X + i * CELL_SIZE, GRID_Y),
                (GRID_X + i * CELL_SIZE, GRID_Y + GRID_HEIGHT),
                thickness,
            )

    def draw_numbers(self, prev_board, board, color):
        """Draws numbers on the Sudoku board."""
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                if board[row][col] != 0 and prev_board[row][col] == 0:
                    text = self.font.render(str(board[row][col]), True, color)
                    text_rect = text.get_rect(
                        center=(
                            GRID_X + (col + 0.5) * CELL_SIZE,
                            GRID_Y + (row + 0.5) * CELL_SIZE,
                        )
                    )
                    self.screen.blit(text, text_rect)

    def draw_remaining_domains(self, board, remaining_domains, color):
        """Draws possible numbers in fixed 3x3 pencil-mark positions inside each empty cell."""
        sub_step = CELL_SIZE // 3
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                if board[row][col] == 0:
                    possibilities = remaining_domains[row][col]
                    is_single = len(possibilities) == 1
                    num_color = GREEN if is_single else color
                    for num in sorted(possibilities):
                        slot = num - 1
                        pos_x = GRID_X + col * CELL_SIZE + (slot % 3) * sub_step + 6
                        pos_y = GRID_Y + row * CELL_SIZE + (slot // 3) * sub_step + 4
                        text = self.domain_digit_cache.get((num, num_color))
                        if text is None:
                            text = self.small_font.render(str(num), True, num_color)
                            self.domain_digit_cache[(num, num_color)] = text
                        self.screen.blit(text, (pos_x, pos_y))

    def draw_conflicts(self):
        for r, c in self.conflicts:
            rect = pygame.Rect(
                GRID_X + c * CELL_SIZE + 2,
                GRID_Y + r * CELL_SIZE + 2,
                CELL_SIZE - 4,
                CELL_SIZE - 4,
            )
            pygame.draw.rect(self.screen, ORANGE, rect, width=3, border_radius=3)

    def find_conflicts(self, board):
        conflicts = set()
        for r in range(9):
            for c in range(9):
                value = board[r][c]
                if value == 0:
                    continue

                for i in range(9):
                    if i != c and board[r][i] == value:
                        conflicts.add((r, c))
                        conflicts.add((r, i))
                    if i != r and board[i][c] == value:
                        conflicts.add((r, c))
                        conflicts.add((i, c))

                box_r = (r // 3) * 3
                box_c = (c // 3) * 3
                for i in range(box_r, box_r + 3):
                    for j in range(box_c, box_c + 3):
                        if (i, j) != (r, c) and board[i][j] == value:
                            conflicts.add((r, c))
                            conflicts.add((i, j))
        return conflicts

    def save_board_state(self):
        return {
            "guess": [row.copy() for row in self.board.guess_board],
            "answer": [row.copy() for row in self.board.answer_board],
            "domains": [[cell.copy() for cell in row] for row in self.board.remaining_domains],
            "conflicts": self.conflicts.copy(),
        }

    def restore_board_state(self):
        if self.pending_restore is None:
            return

        self.board.guess_board = self.pending_restore["guess"]
        self.board.answer_board = self.pending_restore["answer"]
        self.board.remaining_domains = self.pending_restore["domains"]
        self.conflicts = self.pending_restore["conflicts"]

        self.pending_restore = None
        self.set_status("Ready", BLUE)
        self.refresh()

    def get_candidate_board(self):
        return self.board.combine_boards(
            self.board.combine_boards(self.board.layout_board, self.board.guess_board),
            self.board.answer_board,
        )

    def reset_board(self):
        """Resets guesses, answers, domains, and conflicts back to the loaded puzzle clues."""
        if not self.has_loaded_puzzle or self.is_solving:
            return

        self.board.guess_board = [row.copy() for row in self.board.empty_board]
        self.board.answer_board = [row.copy() for row in self.board.empty_board]
        self.conflicts = set()
        self.pending_restore = None
        self.initialize_domains()
        self.set_status("Ready", BLUE)
        self.refresh()

    def solver_refresh(self):
        """Callback passed to solver algorithms to pace animation and keep UI responsive."""
        start = time.perf_counter()

        if self._get_step_delay_seconds() == 0.0:
            if start - self.last_refresh_time >= INSTANT_FRAME_INTERVAL:
                self.process_solver_events()
                self.refresh()
                self.last_refresh_time = time.perf_counter()
            return

        self.process_solver_events()
        self.refresh()

        while not self.stop_requested and not self.is_paused:
            # Read the slider again so a speed change applies immediately.
            remaining = start + self._get_step_delay_seconds() - time.perf_counter()
            if remaining <= 0:
                break
            time.sleep(min(0.015, remaining))
            self.process_solver_events()
            self.refresh()

        self.last_refresh_time = time.perf_counter()

    def solve_clicked(self, time_delta):
        """Handles the Solve button click event."""
        if not self.has_loaded_puzzle:
            self.show_message("Sudoku", "Please load a Sudoku puzzle first.")
            return

        do_plain_dfs = self.dfs_checkbox.get_single_selection() is not None
        do_unary_check = self.unary_checkbox.get_single_selection() is not None
        do_forward_checking = self.fc_checkbox.get_single_selection() is not None
        do_arc_consistency = self.arc_checkbox.get_single_selection() is not None
        do_mrv = self.mrv_checkbox.get_single_selection() is not None
        do_degree = self.degree_checkbox.get_single_selection() is not None
        do_lcv = self.lcv_checkbox.get_single_selection() is not None
        do_local_search = self.local_search_checkbox.get_single_selection() is not None

        if do_local_search and any(
            [
                do_plain_dfs,
                do_unary_check,
                do_forward_checking,
                do_arc_consistency,
                do_mrv,
                do_degree,
                do_lcv,
            ]
        ):
            self.show_message(
                "Incompatible Options",
                "Local Search cannot be combined with CSP backtracking or heuristic options. "
                "Please deselect either Local Search or the other options.",
            )
            return

        previous_state = self.save_board_state()

        self.board.guess_board = [row.copy() for row in self.board.empty_board]
        self.board.answer_board = [row.copy() for row in self.board.empty_board]
        self.initialize_domains()

        self.conflicts = set()
        self.is_solving = True
        self.is_paused = False
        self.stop_requested = False
        self.last_refresh_time = 0.0

        self.set_status("Solving...", ORANGE)
        self.update_control_states()
        self.refresh()

        success = None
        error = None

        try:
            if do_local_search:
                variable_selection = self._get_dropdown_value(self.var_sel_dropdown)
                tie_breaking_policy = self._get_dropdown_value(self.tie_break_dropdown)

                try:
                    random_walk_probability = float(self.rw_entry.get_text().strip())
                    random_walk_probability = max(0.0, min(1.0, random_walk_probability))
                    self.rw_entry.set_text(
                        f"{random_walk_probability:.2f}".rstrip("0").rstrip(".") or "0.0"
                    )
                except ValueError:
                    random_walk_probability = 0.0
                    self.rw_entry.set_text("0.0")

                max_steps = self._read_max_steps()

                success = self.sudoku.local_search_solve(
                    board=self.board,
                    refresh=self.solver_refresh,
                    get_stop_event=self.get_stop_event,
                    max_steps=max_steps,
                    variable_selection=variable_selection,
                    tie_breaking_policy=tie_breaking_policy,
                    random_walk_probability=random_walk_probability,
                )
            else:
                success = self.sudoku.mycsp_solve(
                    self.board,
                    do_plain_dfs,
                    do_unary_check,
                    do_forward_checking,
                    do_arc_consistency,
                    do_mrv,
                    do_degree,
                    do_lcv,
                    self.solver_refresh,
                    self.get_stop_event,
                )

        except StopAlgorithmException:
            success = None

        except Exception as exc:
            traceback.print_exc()
            error = exc

        finally:
            self.is_solving = False
            self.is_paused = False
            self.update_control_states()

        if error is not None:
            self.set_status("Error", RED)
            self.refresh()
            self.show_message("Unexpected Error", f"An error occurred while solving: {error}")

        elif self.stop_requested or success is None:
            self.reset_board()

        elif success is True:
            self.conflicts = self.find_conflicts(self.get_candidate_board())
            self.set_status("Solved!", GREEN)
            self.refresh()

        elif success is False:
            candidate = self.get_candidate_board()
            self.board.guess_board = [row.copy() for row in candidate]
            self.board.answer_board = [row.copy() for row in self.board.empty_board]
            self.conflicts = self.find_conflicts(candidate)
            self.pending_restore = previous_state
            self.set_status("Unsolvable", RED)
            self.refresh()
            self.failure_dialog = self.show_message("Error", "The puzzle was not solvable!")

    def load_clicked(self):
        if self.file_dialog is not None and self.file_dialog.alive():
            return

        initial_dir = os.path.join(os.getcwd(), "layouts")
        if not os.path.isdir(initial_dir):
            initial_dir = os.getcwd()

        self.file_dialog = pygame_gui.windows.UIFileDialog(
            rect=pygame.Rect((WIDTH - 460) // 2, (HEIGHT - 440) // 2, 460, 440),
            manager=self.manager,
            window_title="Select a Sudoku layout",
            initial_file_path=initial_dir,
            allow_existing_files_only=True,
            allowed_suffixes={".sudoku"},
        )

    def process_loaded_file(self, path):
        try:
            new_sudoku = Layout(path)
            new_board = new_sudoku.get_clues()
        except Exception as exc:
            traceback.print_exc()
            self.show_message("Invalid Sudoku File", f"Could not load the selected file: {exc}")
            return

        self.layout_path = path
        self.sudoku = new_sudoku
        self.board.layout_board = new_board
        self.board.guess_board = [row.copy() for row in self.board.empty_board]
        self.board.answer_board = [row.copy() for row in self.board.empty_board]

        self.conflicts = set()
        self.pending_restore = None
        self.failure_dialog = None

        self.initialize_domains()
        self.has_loaded_puzzle = True
        self.set_status("Ready", BLUE)
        self.update_control_states()
        self.refresh()

    def _update_hovered_cell(self, mouse_pos):
        mx, my = mouse_pos
        if GRID_X <= mx < GRID_X + GRID_WIDTH and GRID_Y <= my < GRID_Y + GRID_HEIGHT:
            col = (mx - GRID_X) // CELL_SIZE
            row = (my - GRID_Y) // CELL_SIZE
            self.hovered_cell = (row, col)
        else:
            self.hovered_cell = None

    def process_solver_events(self):
        for event in pygame.event.get():
            self.manager.process_events(event)

            if event.type == pygame.QUIT:
                self.running = False
                self.stop_requested = True

            elif event.type == pygame.MOUSEMOTION:
                self._update_hovered_cell(event.pos)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    self.is_paused = not self.is_paused
                    self.pause_button.set_text("Resume" if self.is_paused else "Pause")
                    self.set_status("Paused" if self.is_paused else "Solving...", ORANGE)
                elif event.key == pygame.K_ESCAPE:
                    self.stop_requested = True

            elif event.type == pygame_gui.UI_BUTTON_PRESSED:
                if event.ui_element == self.solve_button:
                    self.stop_requested = True
                elif event.ui_element == self.pause_button:
                    self.is_paused = not self.is_paused
                    self.pause_button.set_text("Resume" if self.is_paused else "Pause")
                    self.set_status("Paused" if self.is_paused else "Solving...", ORANGE)

        now = time.perf_counter()
        self.manager.update(min(now - self.last_event_time, 0.1))
        self.last_event_time = now
        return self.stop_requested

    def get_stop_event(self) -> bool:
        """Checks for user interaction events to determine if solving should stop."""
        if (
            not self.is_paused
            and self._get_step_delay_seconds() == 0.0
            and time.perf_counter() - self.last_event_time < EVENT_POLL_INTERVAL
        ):
            return self.stop_requested
        stop_requested = self.process_solver_events()

        while self.is_paused and not stop_requested:
            stop_requested = self.process_solver_events()
            if self.is_paused and not stop_requested:
                self.refresh()
                self.clock.tick(30)

        return stop_requested

    def refresh(self):
        """Refreshes the UI by redrawing the Sudoku board, panels, and UI elements."""
        self.draw_grid()
        self.draw_header()
        self.draw_panel_chrome()
        self.draw_board_footer()
        self.draw_conflicts()

        if not self.has_loaded_puzzle:
            message = self.prompt_font.render("Click 'Load' or press Ctrl+O to open a puzzle", True, WHITE)
            message_rect = message.get_rect(
                center=(GRID_X + GRID_WIDTH // 2, GRID_Y + GRID_HEIGHT // 2)
            )
            box = message_rect.inflate(28, 22)
            pygame.draw.rect(self.screen, PANEL_BG, box, border_radius=10)
            pygame.draw.rect(self.screen, PANEL_BORDER, box, width=1, border_radius=10)
            self.screen.blit(message, message_rect)
        else:
            self.draw_numbers(self.board.empty_board, self.board.layout_board, WHITE)
            self.draw_numbers(self.board.layout_board, self.board.guess_board, BLUE)
            self.draw_numbers(
                self.board.combine_boards(self.board.layout_board, self.board.guess_board),
                self.board.answer_board,
                RED,
            )
            self.draw_remaining_domains(
                self.get_candidate_board(),
                self.board.remaining_domains,
                GRAY,
            )

        self.manager.draw_ui(self.screen)
        pygame.display.flip()

    def main(self):
        """Main loop for the Sudoku CSP GUI."""
        self.board = Board()
        self.has_loaded_puzzle = False
        self.running = True
        self.update_control_states()

        while self.running:
            time_delta = self.clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                elif event.type == pygame.MOUSEMOTION:
                    self._update_hovered_cell(event.pos)

                elif event.type == pygame.KEYDOWN:
                    is_typing = self.rw_entry.is_focused or self.max_steps_entry.is_focused
                    mods = pygame.key.get_mods()
                    if event.key == pygame.K_o and (mods & pygame.KMOD_CTRL):
                        self.load_clicked()
                    elif not is_typing and event.key == pygame.K_RETURN:
                        self.solve_clicked(time_delta)

                elif event.type == pygame_gui.UI_BUTTON_PRESSED:
                    if event.ui_element == self.solve_button:
                        self.solve_clicked(time_delta)
                    elif event.ui_element == self.load_button:
                        self.load_clicked()

                elif event.type == pygame_gui.UI_SELECTION_LIST_NEW_SELECTION:
                    self._handle_selection_change(event.ui_element, is_new_selection=True)

                elif event.type == pygame_gui.UI_SELECTION_LIST_DROPPED_SELECTION:
                    self._handle_selection_change(event.ui_element, is_new_selection=False)

                elif event.type == pygame_gui.UI_FILE_DIALOG_PATH_PICKED:
                    self.process_loaded_file(event.text)
                    self.file_dialog = None

                elif event.type == pygame_gui.UI_WINDOW_CLOSE:
                    if event.ui_element == self.failure_dialog:
                        self.restore_board_state()
                        self.failure_dialog = None
                    elif event.ui_element == self.file_dialog:
                        self.file_dialog = None

                self.manager.process_events(event)

            self.manager.update(time_delta)
            self.refresh()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    sudoku_gui = SudokuGUI()
    sudoku_gui.main()