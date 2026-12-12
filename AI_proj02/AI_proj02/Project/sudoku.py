
from pathlib import Path
import numpy as np
from myCSP.mycsp import *
from local_search import MinConflicts
from board import Board
from refresher import Refresher, LocalSearchRefresher
from exceptions import StopAlgorithmException

from typing import Callable


class Layout:
    """Represents a Sudoku puzzle and manages its solving process.

    Supports solving the puzzle using the custom myCSP solver
    and the Min-Conflicts local search algorithm.

    Attributes
    ----------
    clues : list[list[int]]
        Initial Sudoku clues represented as a 9x9 grid.
        Zero represents an empty cell.
    """

    def __init__(self, path):
        """Load and validate a Sudoku puzzle from a .sudoku file.

        :param path: Path to the Sudoku puzzle file.
        :raises ValueError: If the file has an invalid extension, format,
            value, or violates Sudoku constraints.
        """

        path = Path(path)

        if path.suffix.lower() != ".sudoku":
            raise ValueError("The file must have a .sudoku extension.")

        try:
            text = path.read_text()
        except OSError as exc:
            raise ValueError(f"Could not read the Sudoku file: {exc}") from exc

        words = text.split()

        if len(words) != 81:
            raise ValueError(
                f"Invalid Sudoku file: expected 81 values, got {len(words)}."
            )

        numbers = []

        for index, word in enumerate(words):
            if word == "_":
                numbers.append(0)
                continue

            try:
                number = int(word)
            except ValueError:
                raise ValueError(
                    f"Invalid value '{word}' at position {index + 1}."
                )

            if not 0 <= number <= 9:
                raise ValueError(
                    f"Value {number} at position {index + 1} "
                    "must be between 0 and 9."
                )

            numbers.append(number)

        self.clues = np.reshape(numbers, (9, 9)).tolist()

        self.validate_clues()

    def validate_clues(self):
        """Check whether the initial clues violate Sudoku constraints.

        :raises ValueError: If duplicate clues exist in any row, column,
            or 3x3 block.
        """

        # Check rows
        for row in range(9):
            values = [
                value for value in self.clues[row] if value != 0
            ]

            if len(values) != len(set(values)):
                raise ValueError(
                    f"Invalid puzzle: duplicate clues in row {row + 1}."
                )

        # Check columns
        for col in range(9):
            values = [
                self.clues[row][col]
                for row in range(9)
                if self.clues[row][col] != 0
            ]

            if len(values) != len(set(values)):
                raise ValueError(
                    f"Invalid puzzle: duplicate clues in column {col + 1}."
                )

        # Check 3x3 blocks
        for block_row in range(0, 9, 3):
            for block_col in range(0, 9, 3):
                values = [
                    self.clues[row][col]
                    for row in range(block_row, block_row + 3)
                    for col in range(block_col, block_col + 3)
                    if self.clues[row][col] != 0
                ]

                if len(values) != len(set(values)):
                    raise ValueError(
                        "Invalid puzzle: duplicate clues in a 3x3 block."
                    )

    def get_clues(self):
        """Return a copy of the initial Sudoku clues.

        :return: A 9x9 grid containing the initial clues.
        """
        return [row.copy() for row in self.clues]

    def clear_solution(self, board: Board):
        """Clear temporary guesses and previous solutions from the board.

        :param board: The Sudoku board whose solving state should be reset.
        """

        board.guess_board = [
            row.copy() for row in board.empty_board
        ]

        board.answer_board = [
            row.copy() for row in board.empty_board
        ]

        board.remaining_domains = [
    [
        {self.clues[row][col]} if self.clues[row][col] != 0 else set(range(1, 10))
        for col in range(9)
    ]
    for row in range(9)
]

    def mycsp_solve(
        self,
        board: Board,
        do_plain_dfs: bool,
        do_unary_check: bool,
        do_forward_checking: bool,
        do_arc_consistency: bool,
        do_mrv: bool,
        do_degree: bool,
        do_lcv: bool,
        refresh: Callable[[], None],
        get_stop_event: Callable[[], bool]
    ) -> bool:
        """
        Solves the Sudoku puzzle using the custom myCSP solver.
        Returns True if a solution is found, otherwise False.
        """

        my_clear()

        # YOUR CODE: Create a 9x9 Sudoku variable array using myVarArray.
        # Use "sudoku" as the array name and 1..9 as the domain.

        sudoku = myVarArray("sudoku", [9, 9], range(1, 10))

        # YOUR CODE: Create the Sudoku constraints:
        # 1. Unary constraints for the given clues.
        # 2. AllDifferent constraints for each row.
        # 3. AllDifferent constraints for each column.
        # 4. AllDifferent constraints for each 3x3 block.
        # Add all constraints to the constraint graph using my_satisfy().

        constraints = []

        # 1. unary constraints: sudoku[row][col] = clue for every given cell
        for row in range(9):
            for col in range(9):
                if self.clues[row][col] != 0:
                    constraints.append(
                        myUnaryConstraint(sudoku[row][col], self.clues[row][col], "=")
                    )

        # 2. one AllDifferent for each of the 9 rows
        for row in range(9):
            constraints.append(
                myAllDifferent([sudoku[row][col] for col in range(9)])
            )

        # 3. one AllDifferent for each of the 9 columns
        for col in range(9):
            constraints.append(
                myAllDifferent([sudoku[row][col] for row in range(9)])
            )

        # 4. one AllDifferent for each of the 9 blocks of size 3x3
        for block_row in range(0, 9, 3):
            for block_col in range(0, 9, 3):
                constraints.append(
                    myAllDifferent([
                        sudoku[row][col]
                        for row in range(block_row, block_row + 3)
                        for col in range(block_col, block_col + 3)
                    ])
                )

        # build the constraint graph g
        my_satisfy(constraints)

        refresher = Refresher(
            sudoku,
            board,
            refresh,
            get_stop_event
        )

        try:
            success = my_solve(
                do_plain_dfs,
                do_unary_check,
                do_forward_checking,
                do_arc_consistency,
                do_mrv,
                do_degree,
                do_lcv,
                refresher
            )

            print(f"nodes={stats['nodes']}, backtracks={stats['backtracks']}, "
                f"arc_checks={stats['arc_checks']}, domain_values_removed={stats['domain_values_removed']}")

            if success:
                solution = [
                    [sudoku[row][col].value for col in range(9)]
                    for row in range(9)
                ]

                board.answer_board = solution

                board.guess_board = [
                    row.copy() for row in board.empty_board
                ]

                refresh()
                return True

            candidate = board.combine_boards(
                board.layout_board,
                board.guess_board
            )

            board.guess_board = [
                row.copy() for row in candidate
            ]

            board.answer_board = [
                row.copy() for row in board.empty_board
            ]

            refresh()
            return False

        except StopAlgorithmException:
            self.clear_solution(board)
            refresh()
            raise

        
    def local_search_solve(
        self,
        board: Board,
        refresh: Callable[[], None],
        get_stop_event: Callable[[], bool],
        max_steps=10000,
        variable_selection="random",
        tie_breaking_policy="random",
        random_walk_probability=0
    ) -> bool:

        """Solve the Sudoku puzzle using the Min-Conflicts local search algorithm.

        :param board: The Sudoku board to update.
        :param refresh: Callback function for refreshing the UI.
        :param get_stop_event: Callback function that checks whether the
            solving process should stop.
        :param max_steps: Maximum number of repair iterations.
        :param variable_selection: Strategy for selecting a conflicted variable.
        :param tie_breaking_policy: Strategy for resolving selection ties.
        :param random_walk_probability: Probability of choosing a random value.
        :return: True if a solution is found, False otherwise.
        """

        self.clear_solution(board)

        refresher = LocalSearchRefresher(
            board,
            refresh,
            get_stop_event
        )

        algorithm = MinConflicts(
            initial_board=self.get_clues(),
        )

        try:
            result = algorithm.solve(
                max_steps=max_steps,
                variable_selection=variable_selection,
                tie_breaking=tie_breaking_policy,
                random_walk_probability=random_walk_probability,
                refresh=refresher.refresh_screen
            )

            print(f"Candidate solution found in {result['steps']} steps.")

            if result["success"]:
                board.answer_board = result["board"]

                board.guess_board = [
                    row.copy() for row in board.empty_board
                ]

                refresh()
                return True

            board.guess_board = [
                row.copy() for row in result["board"]
            ]

            board.answer_board = [
                row.copy() for row in board.empty_board
            ]

            refresh()
            return False

        except StopAlgorithmException:
            self.clear_solution(board)
            refresh()
            raise

