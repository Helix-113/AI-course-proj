
from typing import List, Set, Union

my_variables: List['myVariable'] = []
max_domain_size = 0


class myVariable:
    """
    A class representing a single variable with a domain of possible values.
    """

    def __init__(self, name: str, domain: List[int]) -> None:
        self.name = name

        self.domain: Set[int] = set(domain)
        self.remaining_domain: Set[int] = self.domain.copy()

        self.value: Union[int, None] = None

        my_variables.append(self)

        global max_domain_size
        max_domain_size = max(max_domain_size, len(self.domain))

    def assign(self, value: int) -> None:
        if value in self.remaining_domain:
            self.value = value
        else:
            raise ValueError("Value not in remaining domain")

    def remove_from_domain(self, value: int) -> None:
        self.remaining_domain.discard(value)

    def __repr__(self) -> str:
        return self.name

    def __str__(self) -> str:
        return self.name


def my_value(v: myVariable) -> Union[int, None]:
    return v.value


def my_remaining_domain(v: myVariable) -> Set[int]:
    return v.remaining_domain
