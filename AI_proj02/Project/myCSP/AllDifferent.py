from myCSP.myVariable import *
from myCSP.myConstraint import *
from typing import List

class myAllDifferent:
    """
    A class representing an all-different constraint on a set of variables.
    """
    def __init__(self, variables: List[myVariable]) -> None:
        """
        Initialize the all-different constraint with a list of variables.
        Creates binary constraints for each pair of variables to enforce distinct values.
        """

        if len(set(variables)) != len(variables):
            raise ValueError("Duplicate variables are not allowed.")
        self.vars = variables
        self.constraints = [
            myBinaryConstraint(variables[i], variables[j], "!=")
            for i in range(len(variables)) for j in range(i + 1, len(variables))
        ]
    
    def get_constraints(self) -> List[myBinaryConstraint]:
        """
        Return the list of binary constraints enforcing the all-different condition.
        """
        return self.constraints

    def is_satisfied(self) -> bool:
        """
        Check if all binary constraints are satisfied.
        """
        return all(constraint.is_satisfied() for constraint in self.constraints)
