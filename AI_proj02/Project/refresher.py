from typing import Callable, List
from myCSP.myVarArray import myVarArray, my_values, my_remaining_domains
from myCSP.myVariable import *
from board import Board
from exceptions import StopAlgorithmException
import time

INSTANT_UPDATE_INTERVAL = 0.3

def _instant_checker(refresh) -> Callable[[], bool]:
    """
    Returns a function telling whether the GUI speed slider is on Instant.
    The GUI is found through the bound refresh callback, so callers need no change.
    """
    gui = getattr(refresh, "__self__", None)
    get_delay = getattr(gui, "_get_step_delay_seconds", None)
    if get_delay is None:
        return lambda: False
    return lambda: get_delay() == 0.0

class Refresher:
    """
    Handles real-time visualization updates for the CSP solver.
    Tracks changes in variable assignments and remaining domains, 
    refreshing the display when necessary.
    """
    
    def __init__(self, vars: myVarArray, board: Board, refresh: Callable[[],None], get_stop_event: Callable[[], bool]):
        """
        Initializes the Refresher.

        Args:
            vars (myVarArray): The array of CSP variables (board numbers).
            board (Board): The board representation used for visualization.
            real_time (bool): Whether updates should be displayed in real time.
            refresh (Callable[[], None]): Function to refresh the visualization.
            get_stop_event (Callable[[], bool]): Function to check if the algorithm should stop.
            It also handles UI events.
        """
        self.vars = vars
        self.board = board
        self.refresh = refresh
        self.get_stop_event = get_stop_event
        self.is_instant = _instant_checker(refresh)
        self.last_refresh_time = 0

        # Stores the previous state of the board to detect changes.
        self.prev_guess_board = [row.copy() for row in board.guess_board]

        self.prev_remaining_domains = [
                [cell.copy() for cell in row]
                for row in board.remaining_domains
                ]

    def refresh_screen(self):
        """
        Updates the visualization and checks for stop conditions.
        In Instant mode most steps are skipped to keep the solver fast,
        but a complete assignment is always written to the board.
        """
        values = my_values(self.vars)

        if (
            not self.is_instant()
            or time.monotonic() - self.last_refresh_time >= INSTANT_UPDATE_INTERVAL
            or all(None not in row for row in values)
        ):
            self._update_board(values)

        if self.get_stop_event():
            raise StopAlgorithmException()

    def _update_board(self, values):
        self.board.guess_board = [[0 if u is None else u for u in row] for row in values]
        self.board.remaining_domains = my_remaining_domains(self.vars)

        if self.changed():
            # The speed slider (inside refresh) controls the pacing.
            self.refresh()
            self.last_refresh_time = time.monotonic()
            self.prev_guess_board = [row.copy() for row in self.board.guess_board]
            self.prev_remaining_domains = [
                [cell.copy() for cell in row] for row in self.board.remaining_domains
            ]

    def changed(self) -> bool:
        """
        Checks whether the board state has changed since the last update.

        Returns:
            bool: True if either the variable assignments or remaining domains have changed, False otherwise.
        """
        return self.prev_guess_board != self.board.guess_board or \
               self.prev_remaining_domains != self.board.remaining_domains



class LocalSearchRefresher:
    def __init__(
        self,
        board: Board,
        refresh: Callable[[], None],
        get_stop_event: Callable[[], bool]
    ):
        self.board = board
        self.refresh = refresh
        self.get_stop_event = get_stop_event
        self.is_instant = _instant_checker(refresh)
        self.last_refresh_time = 0

    def refresh_screen(self, current_board):
        if self.get_stop_event():
            raise StopAlgorithmException()

        self.board.guess_board = [
            row.copy() for row in current_board
        ]

        current_time = time.monotonic()

        if (
            not self.is_instant()
            or time.monotonic() - self.last_refresh_time >= INSTANT_UPDATE_INTERVAL
        ):
            self.refresh()
            self.last_refresh_time = time.monotonic()
