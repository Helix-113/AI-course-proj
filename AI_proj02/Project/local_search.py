import random 
import time
from typing import Set, Tuple

class MinConflicts:

    """Min-conflicts solver for a single 9x9 Sudoku instance.

    The solver starts with a complete assignment by randomly filling
    empty cells, then iteratively repairs conflicts until a valid
    Sudoku solution is found or the maximum number of steps is reached.

    Attributes
    ----------
    initial_board : list[list[int]]
        Defensive copy of the puzzle; 0 means "empty". Kept unchanged so the
        solver can be restarted / re-initialised many times.
    variables : list[tuple[int, int]]
        Coordinates of the empty cells, i.e. the CSP variables (row-major order).
    fixed_cells : set[tuple[int, int]]
        Coordinates of the clues. Read-only during the search.
    board : list[list[int]] | None
        Current complete assignment; created by initialize().
    steps : int
        Number of repair iterations performed so far (performance measure).
    """

    def __init__(self , initial_board):

        """Initialize the Min-conflicts solver.

        :param initial_board: The initial 9x9 Sudoku puzzle. Zero represents
            an empty cell.
        """

        self.initial_board = [row.copy() for row in initial_board]

        self.variables = [
            (r, c)
            for r in range(9)
            for c in range(9)
            if initial_board[r][c] == 0
        ]

        self.fixed_cells = {
            (r, c)
            for r in range(9)
            for c in range(9)
            if initial_board[r][c] != 0
        }

        self.board = None
        self.steps = 0
    def initialize(self):

        """Create the starting point of the local search.

        Start from the clues and fill every variable with a uniformly random
        value in 1..9. The result is a COMPLETE assignment (no zeros)
        """
        
        self.board = [row.copy() for row in self.initial_board]

        for r, c in self.variables:
            self.board[r][c] = random.randint(1, 9)

    def get_peers(self, r, c) -> Set[Tuple[int, int]]:

        """Return all cells that share a constraint with the given cell.

        The returned set excludes the cell itself.

        :param r: Row index of the cell.
        :param c: Column index of the cell.
        :return: A set of coordinates of the cell's peers.
        """

        peers = set()

        # YOUR CODE
        for i in range(9):
            if i != c:
                peers.add((r, i))      # same row
            if i != r:
                peers.add((i, c))      # same column

        block_r = 3 * (r // 3)
        block_c = 3 * (c // 3)
        for i in range(block_r, block_r + 3):
            for j in range(block_c, block_c + 3):
                if (i, j) != (r, c):
                    peers.add((i, j))  # same 3x3 block (cells already in the set are not added twice)

        return peers
    

    def count_conflicts(self, r, c , value) -> int:

        """Count the conflicts caused by assigning a value to a cell.

        :param r: Row index of the cell.
        :param c: Column index of the cell.
        :param value: Candidate value to evaluate.
        :return: Number of peers that currently contain the given value.
        """

        # YOUR CODE
        # fixed cells are also on the board, so conflicts with them are counted too
        conflicts = 0
        for pr, pc in self.get_peers(r, c):
            if self.board[pr][pc] == value:
                conflicts += 1

        return conflicts

    def get_conflicted_variables(self) -> Set[Tuple[int, int]]:

        """Return the set of variables that currently violate a constraint.

        :return: A set of coordinates of conflicted variables.
        """

        # YOUR CODE
        # only the empty cells of the puzzle (self.variables) can be conflicted variables,
        # the clues are never returned even if one of their peers has the same value
        conflicted = set()
        for r, c in self.variables:
            if self.count_conflicts(r, c, self.board[r][c]) > 0:
                conflicted.add((r, c))

        return conflicted

    def select_variable(self, conflicted, variable_selection="random", tie_breaking_policy="random") -> Tuple[int, int]:

        """Choose which conflicted variable to repair.

        :param conflicted: Set of currently conflicted variable coordinates.
        :param variable_selection: Strategy for selecting a variable.
        :param tie_breaking_policy: Strategy for resolving ties.
        :return: Coordinates of the selected variable.
        """

        if variable_selection == "random":
            # YOUR CODE
            # (sorted only to make the list order independent of the set order)
            return random.choice(sorted(conflicted))

        if variable_selection == "max_conflicts":
            # YOUR CODE

            # Use break tie to select among candidates with the same maximum conflicts
            scores = {
                (r, c): self.count_conflicts(r, c, self.board[r][c])
                for r, c in sorted(conflicted)
            }
            highest = max(scores.values())
            candidates = [cell for cell, score in scores.items() if score == highest]

            return self.break_tie(candidates, tie_breaking_policy)
        raise ValueError("Unknown variable selection policy")

    def break_tie(self, candidates, tie_breaking_policy="random") -> Tuple[int, int]:

        """Resolve a tie between equally good candidates.

        :param candidates: Variables with equal selection scores.
        :param tie_breaking_policy: Strategy for choosing among candidates.
        :return: Coordinates of the selected variable.
        """

        if isinstance(candidates, (list, tuple)):
            candidates = list(candidates)
        else:
            candidates = sorted(candidates)

        if tie_breaking_policy == "random":
            # YOUR CODE
            return random.choice(candidates)

        if tie_breaking_policy == "first":
            # YOUR CODE
            return candidates[0]

        if tie_breaking_policy == "More Reducing Conflicts":
            # YOUR CODE
            # for each candidate: current conflicts - conflicts of its best possible value
            best_gain = None
            best_cells = []

            for r, c in candidates:
                current = self.count_conflicts(r, c, self.board[r][c])
                lowest = min(self.count_conflicts(r, c, val) for val in range(1, 10))
                gain = current - lowest

                if best_gain is None or gain > best_gain:
                    best_gain = gain
                    best_cells = [(r, c)]
                elif gain == best_gain:
                    best_cells.append((r, c))

            # candidates that are still tied after this are chosen randomly
            return random.choice(best_cells)

        raise ValueError("Unknown tie-breaking policy")

    def select_value(self, r, c , random_walk_probability=0) -> int:

        """Choose a new value for the selected variable.

        :param r: Row index of the selected cell.
        :param c: Column index of the selected cell.
        :param random_walk_probability: Probability of choosing a random value.
        :return: The selected value.
        """

        # YOUR CODE(Implement random walk if random_walk_probability)
        if random_walk_probability > 0 and random.random() < random_walk_probability:
            return random.randint(1, 9)

        # YOUR CODE(Implement min-conflicts value selection)
        scores = {val: self.count_conflicts(r, c, val) for val in range(1, 10)}
        lowest = min(scores.values())
        candidates = [val for val, score in scores.items() if score == lowest]

        return random.choice(candidates)

    def is_solved(self) -> bool:

        """Check whether the current board is a valid, complete Sudoku solution.

        :return: True if the puzzle is solved, False otherwise.
        """

        # YOUR CODE
        if self.board is None:
            return False

        digits = set(range(1, 10))

        # a group of 9 cells is valid only if it holds exactly the digits 1..9
        # (this also rejects zeros and repeated values)
        for i in range(9):
            if set(self.board[i]) != digits:
                return False
            if {self.board[r][i] for r in range(9)} != digits:
                return False

        for block_r in range(0, 9, 3):
            for block_c in range(0, 9, 3):
                block = {
                    self.board[r][c]
                    for r in range(block_r, block_r + 3)
                    for c in range(block_c, block_c + 3)
                }
                if block != digits:
                    return False

        return True

    def solve(self, max_steps=10000, variable_selection="random", tie_breaking="random", random_walk_probability=0, refresh = None):

        """Run the Min-conflicts algorithm to solve the Sudoku puzzle.

        :param max_steps: Maximum number of repair iterations.
        :param variable_selection: Strategy for selecting a conflicted variable.
            Supported policies: "random", "max_conflicts".
        :param tie_breaking: Strategy for resolving ties between candidates.
            Supported policies: "random", "first", "More Reducing Conflicts".
        :param random_walk_probability: Probability of selecting a random value
            instead of using the min-conflicts heuristic.
        :param refresh: A Refresher object to update the UI during solving.

        :return: A dictionary containing:
            - success: Whether a solution was found.
            - board: The final board assignment.
            - steps: Number of repair iterations performed.
            - time: Execution time in seconds.
        """

        start_time = time.perf_counter()
        self.steps = 0
        self.initialize()

        if refresh:
            refresh(self.board)

        solved = bool(self.is_solved())
        for _ in range(max_steps):
            if solved:
                break

            # YOUR CODE(Get conflicted variables)
            conflicted = self.get_conflicted_variables()

            # no conflict left -> the board is a solution
            if not conflicted:
                solved = bool(self.is_solved())
                break

            # YOUR CODE(Select a variable and assign a new value to it on the board)
            r, c = self.select_variable(conflicted, variable_selection, tie_breaking)
            self.board[r][c] = self.select_value(r, c, random_walk_probability)
            self.steps += 1
            if refresh:
                refresh(self.board)
            solved = bool(self.is_solved())

        return {
            "success": solved,
            "board": self.board,
            "steps": self.steps,
            "time": time.perf_counter() - start_time
        }

