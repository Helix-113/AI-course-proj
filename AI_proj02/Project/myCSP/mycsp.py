"""
Module for solving CSP problems using DFS and Backtracking.

UI Updates:
Call `refresher.refresh_screen()` whenever you make a change
that should be immediately reflected on the Sudoku board.

For example:
- After assigning a value to a variable.
- After removing values from a variable's domain.
- After restoring domains or undoing an assignment (backtracking).

You do not need to call it after every individual operation.

Statistics:
Update the relevant entries in the `stats` dictionary whenever
the corresponding event occurs during the algorithm:

- `nodes`: Number of attempted variable assignments.
- `backtracks`: Number of backtracking operations.
- `arc_checks`: Number of constraint checks between pairs of values
  during arc consistency.
- `domain_values_removed`: Number of values removed from variable domains.

Do not reset the statistics manually. They are reset automatically
when `my_solve()` is called.
"""

from myCSP.myVariable import *
from myCSP.myVarArray import *
from myCSP.myConstraint import *
from myCSP.AllDifferent import *
from board import Board
from refresher import Refresher
import typing

from queue import Queue

# my_variables = [] is declared in myVariable.py
constraint_list = []
g: myConstraintGraph

stats = {"nodes": 0, "backtracks": 0, "arc_checks": 0, "domain_values_removed": 0}

def reset_stats() -> None:
    for k in stats:
        stats[k] = 0

def my_satisfy(constraints: List[Union[myConstraint, myAllDifferent]]) -> None:
    """
    Adds constraints to the constraint list and initializes the constraint graph.
    
    :param constraints: A variable number of constraint objects (either myConstraint or myAllDifferent).
    """
    for constraint in constraints:
        if isinstance(constraint, myAllDifferent):
            constraint_list.extend(constraint.get_constraints())
        else:
            constraint_list.append(constraint)

    global g
    g = myConstraintGraph(constraint_list)
    

def my_solve(do_plain_dfs: bool,
             do_unary_check: bool,
             do_forward_checking: bool, 
             do_arc_consistency: bool, 
             do_mrv: bool,
             do_degree: bool, 
             do_lcv: bool, 
             refresher: Refresher) -> bool:
    """
    Solves the CSP problem using either Plain DFS or Backtracking with optional heuristics and consistency techniques.

    :param do_plain_dfs: if True, performs plain DFS algorithm.
    :param do_unary_check: If True, performs node consistency.
    :param do_forward_checking: if True, applies forward checking during backtracking.
    :param do_arc_consistency: If True, applies arc consistency during backtracking.
    :param do_mrv: If True, applies Minimum Remaining Values (MRV) heuristic.
    :param do_degree: If True, applies Degree heuristic.
    :param do_lcv: If True, applies Least Constraining Value (LCV) heuristic.
    :param refresher: A Refresher object to update the UI during solving.
    :return: True if a solution is found, False otherwise.
    :raises: `StopAlgorithmException` if user clicks on 'Stop' or exit button.
    You do not need to handle this; it's handled in `main.py`.

    Note: Plain DFS runs independently without additional
    heuristics or consistency techniques.
    """
    reset_stats()
    # plain DFS
    if do_plain_dfs:
        return plain_dfs(refresher)

    # node consistency
    if do_unary_check:
        if not node_consistency(refresher):
            return False

    # backtrack 
    if not backtrack(do_forward_checking, do_arc_consistency, do_mrv, do_degree, do_lcv, refresher):
        return False

    return True

def my_clear() -> None:
    """
    Clears variables and constraints for a fresh CSP instance.
    """
    global my_variables, constraint_list, g

    my_variables.clear()
    constraint_list.clear()
    g = None

def node_consistency(refresher: Refresher) -> bool:
    """
    Applies node consistency by filtering values that do not satisfy unary constraints.

    Use `g.is_node_satisfied(v, d)` to check if `d` is satisfied for variable `v`
    
    :param refresher: A Refresher object for updating the UI.
        See the module-level documentation for when to call
        `refresher.refresh_screen()`.
    :return: True if node consistency is maintained, False otherwise.
    """
    for v in my_variables:
        previous_size = len(v.remaining_domain)

        # YOUR CODE: Remove values from v.remaining_domain that violate unary constraints.
        # (we iterate over a copy because the domain is modified inside the loop)
        for d in list(v.remaining_domain):
            if not g.is_node_satisfied(v, d):
                v.remove_from_domain(d)

        removed = previous_size - len(v.remaining_domain)
        stats["domain_values_removed"] += removed
        if removed:
            refresher.refresh_screen()
        if not v.remaining_domain:
            return False

    return True

    

def plain_dfs(refresher: Refresher) -> bool:
    """
    Uninformed Depth-First Search (generate-and-test).
    Only checks constraints once all variables have been assigned.
    :param refresher: A Refresher object for updating the UI.
        See the module-level documentation for when to call
        `refresher.refresh_screen()`.
    :return: True if a solution is found, False otherwise.
    """
    # YOUR CODE
    v = select_static_order_variable()

    # all the variables have a value -> only now the whole table is tested
    if v is None:
        return all(g.is_assignment_consistent(u) for u in my_variables)

    for val in static_order_domains(v):
        stats["nodes"] += 1
        v.assign(val)
        refresher.refresh_screen()

        if plain_dfs(refresher):
            return True

        # this value (and everything below it) failed -> undo it
        v.value = None
        stats["backtracks"] += 1
        refresher.refresh_screen()

    return False

def backtrack(do_forward_checking: bool, do_arc_consistency: bool, do_mrv: bool, do_degree: bool, do_lcv: bool, refresher: Refresher) -> bool:
    """
    Implements backtracking search with optional heuristics.

    Use `g.is_assignment_complete()` to check if every variable has been assigned a value.
    Use `g.is_assignment_consistent(v)` to check if the value assigned to v satisfies all the constraints
    between v and its neighbors. It also checks the unary constraints.
    Use `extract_domains()` and `restore_domains()` to backup and restore domains of all the variables.
    Use `set_doms_to_values()` to set remaining_domain=value for any variable that has been assigned a value.
    This can be useful before calling `inference()` since inference works with only remaining domains and
    not assigned values.

    :param do_forward_checking: If True, apply forward checking inside `inference()` to prune inconsistent
        values from the remaining domains of unassigned neighbors after assigning a value to v.
    :param do_arc_consistency: If True, apply arc consistency (AC-3) inside `inference()` to enforce
        consistency across all arcs in the constraint graph after assigning a value to v.
    :param do_mrv: If True, apply Minimum Remaining Values (MRV) heuristic inside
        `select_unassigned_variable()` to choose the variable with the fewest remaining values.
    :param do_degree: If True, apply Degree heuristic inside `select_unassigned_variable()` to break ties
        (or as a standalone heuristic) by choosing the variable involved in the largest number of
        constraints on other unassigned variables.
    :param do_lcv: If True, apply Least Constraining Value (LCV) heuristic inside `order_domain_values()`
        to order the values of v by how few constraints they impose on neighboring variables.
    :param refresher: A Refresher object for updating the UI.
    See the module-level documentation for when to call
    `refresher.refresh_screen()`.
    :return: True if a solution is found, False otherwise.
    """

    # YOUR CODE
    if g.is_assignment_complete():
        return True

    v = select_unassigned_variable(do_mrv, do_degree)
    if v is None:
        return True

    for val in order_domain_values(v, do_lcv):
        # backup of every remaining domain before this branch
        backup_domains = extract_domains()

        stats["nodes"] += 1
        v.assign(val)
        refresher.refresh_screen()

        if g.is_assignment_consistent(v):
            # assigned variables get a single-valued domain, then propagate
            set_doms_to_values()

            if inference(v, do_forward_checking, do_arc_consistency, refresher):
                if backtrack(do_forward_checking, do_arc_consistency, do_mrv, do_degree, do_lcv, refresher):
                    return True

        # failure: cancel the assignment and bring the domains back
        v.value = None
        restore_domains(backup_domains)
        stats["backtracks"] += 1
        refresher.refresh_screen()

    return False


def inference(v: myVariable, do_forward_checking: bool, do_arc_consistency: bool, refresher: Refresher) -> bool:
    """
    Uses forward-checking methods to eliminate variable domains that cause contradiction in the future.
    :param v: The variable that has just been assigned a value.
    :param do_forward_checking: If True, apply forward checking.
    :param do_arc_consistency: If True, apply arc consistency.
    :param refresher: A Refresher object for updating the UI.
        See the module-level documentation for when to call
        `refresher.refresh_screen()`.
    :return: True if inference succeeds, False if a contradiction is found.
    """
    if do_forward_checking:
        if not forward_checking(v, refresher):
            return False

    if do_arc_consistency:
        if not arc_consistency(refresher):
            return False

    return True

def forward_checking(v: myVariable, refresher: Refresher) -> bool:
    """
    Prunes inconsistent values from the remaining domains of unassigned neighbors of `v`.
    :param v: The variable that has just been assigned a value.
    :param refresher: A Refresher object for updating the UI.
        See the module-level documentation for when to call
        `refresher.refresh_screen()`.
    :return: True if no domain becomes empty, False otherwise.
    """
    # YOUR CODE
    for u in g.neighbors(v):
        if u.value is not None:
            continue

        removed_any = False
        for x in list(u.remaining_domain):
            # x is kept only if it is compatible with the value just given to v
            if not g.is_arc_satisfied(u, v, x, v.value):
                u.remove_from_domain(x)
                stats["domain_values_removed"] += 1
                removed_any = True

        if removed_any:
            refresher.refresh_screen()

        if not u.remaining_domain:
            return False

    return True

def arc_consistency(refresher: Refresher) -> bool:
    """
    Implements the AC-3 algorithm for arc consistency.

    Use `g.get_arcs()` to get a queue containing all arcs in the graph.
    
    :param refresher: A Refresher object for updating the UI.
        See the module-level documentation for when to call
        `refresher.refresh_screen()`.
    :return: True if arc consistency is maintained, False otherwise.
    """
    # YOUR CODE
    queue = g.get_arcs()

    while not queue.empty():
        v1, v2 = queue.get()

        if revise(v1, v2):
            refresher.refresh_screen()

            if not v1.remaining_domain:
                return False

            # the domain of v1 got smaller, so every arc (n, v1) must be checked again
            for n in g.neighbors(v1):
                if n is not v2:
                    queue.put((n, v1))

    return True


def revise(v1: myVariable, v2: myVariable) -> bool:
    """
    Revises the domain of v1 by removing values that do not satisfy arc consistency with v2.

    For checking the satisfiability of any arc, use g.is_arc_satisfied(v1, v2, x1, x2) so 
    the order of values for variables remains consistent.
    
    :param v1: First variable.
    :param v2: Second variable.
    :return: True if the domain of v1 was revised, False otherwise.
    """
    # YOUR CODE
    revised = False

    for x1 in list(v1.remaining_domain):
        has_support = False

        for x2 in v2.remaining_domain:
            stats["arc_checks"] += 1
            if g.is_arc_satisfied(v1, v2, x1, x2):
                has_support = True
                break

        # no x2 in D(v2) works with x1 -> x1 can never be part of a solution
        if not has_support:
            v1.remove_from_domain(x1)
            stats["domain_values_removed"] += 1
            revised = True

    return revised

def select_unassigned_variable(do_mrv: bool, do_degree: bool) -> Optional[myVariable]:
    """
    Selects the next unassigned variable to assign a value to.

    Behavior based on the enabled heuristics:

    - If neither `do_mrv` nor `do_degree` is True: return the first unassigned
      variable in the static order of `my_variables`
      (see `select_static_order_variable`).
    - If `do_mrv` is True: restrict the candidates to the unassigned variables
      with the fewest remaining values
      (see `minimum_remaining_values`).
    - If `do_degree` is True: among the candidates, choose the variable involved
      in the largest number of constraints on other unassigned variables
      (see `degree_heuristic`). When `do_mrv` is also True, this acts as a
      tie-breaker among the MRV candidates.

    :param do_mrv: If True, apply the Minimum Remaining Values (MRV) heuristic.
    :param do_degree: If True, apply the Degree heuristic.
    :return: The selected unassigned variable, or None if all variables have
        already been assigned a value.
    """
    # YOUR CODE
    unassigned = [v for v in my_variables if v.value is None]
    if not unassigned:
        return None

    # no heuristic: just the first one in the static order
    if not do_mrv and not do_degree:
        return select_static_order_variable()

    candidates = unassigned

    if do_mrv:
        candidates = minimum_remaining_values(unassigned)

    # degree heuristic, alone or as the tie-breaker of MRV
    if do_degree:
        return degree_heuristic(candidates)

    # MRV alone: the ties stay in the static order
    return candidates[0]

def select_static_order_variable() -> Optional[myVariable]:
    """
    Selects the first unassigned variable in the static order of `my_variables`.

    This is the default (uninformed) variable ordering used when no heuristic
    (MRV or Degree) is applied. It simply iterates over `my_variables` in the
    order they were declared and returns the first one whose `value` is None.

    :return: The first unassigned variable in `my_variables`, or None if all
        variables have already been assigned a value.
    """
    # YOUR CODE
    for v in my_variables:
        if v.value is None:
            return v

    return None


def minimum_remaining_values(unassigned: List[myVariable]) -> List[myVariable]:
    """
    Returns a list of all unassigned variables tied for the lowest remaining domain count.
    """
    # YOUR CODE
    if not unassigned:
        return []

    smallest = min(len(v.remaining_domain) for v in unassigned)
    return [v for v in unassigned if len(v.remaining_domain) == smallest]

def degree_heuristic(candidates: List[myVariable]) -> myVariable:
    """
    Returns the variable in `candidates` involved in the largest number of constraints
    on other unassigned variables.
    """
    # YOUR CODE
    best = None
    best_degree = -1

    for v in candidates:
        # neighbours (variables that share a constraint with v) that still have no value
        degree = sum(1 for u in g.neighbors(v) if u.value is None)

        # strict '>' keeps the first candidate when there is a tie
        if degree > best_degree:
            best = v
            best_degree = degree

    return best

def order_domain_values(v: myVariable, do_lcv: bool) -> List[int]:
    """
    Returns the values of `v` in the order they should be tried during backtracking.

    - If `do_lcv` is True: order the values using the Least Constraining Value (LCV)
      heuristic (see `least_constraining_value`). Values that impose fewer constraints
      on the neighboring variables (i.e., leave more options for them) come first.
    - If `do_lcv` is False: return the values in the static order of the remaining
      domain (see `static_order_domains`).

    :param v: The variable whose domain values are to be ordered.
    :param do_lcv: If True, apply the Least Constraining Value (LCV) heuristic.
    :return: A list of the values in `v.remaining_domain`, ordered according to
        the selected strategy.
    """
    # YOUR CODE
    if do_lcv:
        return least_constraining_value(v)

    return static_order_domains(v)

def static_order_domains(v: myVariable) -> List[int]:

    return sorted(v.remaining_domain)

def least_constraining_value(v: myVariable) -> List[int]:
    """
    Orders the values in the domain of `v` based on how few constraints they impose on neighboring variables.  
    Values that allow the most options for neighboring variables are prioritized.
    """
    # YOUR CODE
    unassigned_neighbors = [u for u in g.neighbors(v) if u.value is None]

    def eliminated(val: int) -> int:
        # how many values would disappear from the domains of the unassigned neighbors
        count = 0
        for u in unassigned_neighbors:
            for x in u.remaining_domain:
                if not g.is_arc_satisfied(u, v, x, val):
                    count += 1
        return count

    # start from the static (ascending) order, sorted() is stable so ties keep that order
    return sorted(static_order_domains(v), key=eliminated)

def extract_domains() -> Dict[myVariable, Set[int]]:
    """
    Backups all the remaining domains of every variable and returns them.

    :return: A dictionary mapping each variable to a copy of its remaining domain.
    """
    backup_domains = {}
    for v in my_variables:
        backup_domains[v] = v.remaining_domain.copy()
    return backup_domains

def restore_domains(backup_domains: Dict[myVariable, Set[int]]) -> None:
    """
    Sets back the remaining domains of every variable to their becked-up domains.

    :param backup_domains: The previous remaining_domains of all variables.
    """
    for v in my_variables:
        v.remaining_domain = backup_domains[v].copy()

def set_doms_to_values() -> None:
    """
    Sets remaining_domain of all variables with assigned value to their value.

    Use this function after a variable has been assigned a value
    and inference() needs to be called.
    """
    for v in my_variables:
        if v.value is not None:
            v.remaining_domain = set([v.value])
