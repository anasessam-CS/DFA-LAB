"""Validation and tracing for the GUI. The original 90-line algorithm is imported."""
from collections import deque
from dataclasses import dataclass, field

from dfa_minimizer_short import minimize_dfa

MAX_STATES = 8
MAX_SYMBOLS = 4


def tokens(text):
    """Comma-separated or space-separated state/symbol names."""
    return tuple(text.replace(",", " ").split())


@dataclass
class DFA:
    states: tuple
    alphabet: tuple
    delta: dict
    start: str
    final: frozenset

    @classmethod
    def create(cls, states, alphabet, delta, start, final):
        states, alphabet, final = tuple(states), tuple(alphabet), frozenset(final)
        if not 1 <= len(states) <= MAX_STATES:
            raise ValueError(f"Use between 1 and {MAX_STATES} states.")
        if len(set(states)) != len(states):
            raise ValueError("State names must be unique.")
        if any(not q or len(q) > 8 or any(c.isspace() for c in q) for q in states):
            raise ValueError("Use state names of 1-8 characters without spaces.")
        if not 1 <= len(alphabet) <= MAX_SYMBOLS or len(set(alphabet)) != len(alphabet):
            raise ValueError(f"Use 1-{MAX_SYMBOLS} different input symbols.")
        if any(len(a) != 1 or a.isspace() or a in {",", "ε"} for a in alphabet):
            raise ValueError("Each symbol must be one character. ε means empty input.")
        if start not in states:
            raise ValueError("The start state must belong to the state list.")
        if not final <= set(states):
            raise ValueError("Every accepting state must belong to the state list.")
        if set(delta) != set(states):
            raise ValueError("The transition table does not match the state list. Rebuild it.")
        for q in states:
            if set(delta[q]) != set(alphabet):
                raise ValueError(f"State {q} needs one transition for every input symbol.")
            if any(target not in states for target in delta[q].values()):
                raise ValueError(f"A transition from {q} has an unknown target.")
        return cls(states, alphabet, {q: dict(delta[q]) for q in states}, start, final)


def counterexample(left, right):
    """Exact product exploration: None means equivalent, '' is an ε witness."""
    if set(left.alphabet) != set(right.alphabet):
        raise ValueError("Language comparison requires the same alphabet.")
    todo = deque([(left.start, right.start, "")])
    seen = {(left.start, right.start)}
    while todo:
        p, q, word = todo.popleft()
        if (p in left.final) != (q in right.final):
            return word
        for a in left.alphabet:
            pair = left.delta[p][a], right.delta[q][a]
            if pair not in seen:
                seen.add(pair)
                todo.append((*pair, word + a))
    return None


@dataclass
class Result:
    original: DFA
    reduced: DFA
    classes: dict
    removed: tuple


def minimize(machine):
    groups, delta, start, final = minimize_dfa(
        machine.states, machine.alphabet, machine.delta, machine.start, machine.final
    )
    names = tuple(f"G{i}" for i in range(len(groups)))
    reduced = DFA.create(
        names, machine.alphabet,
        {names[i]: {a: names[q] for a, q in row.items()} for i, row in delta.items()},
        names[start], {names[i] for i in final},
    )
    witness = counterexample(machine, reduced)
    if witness is not None:
        raise ValueError(f"Language verification failed for {witness!r}.")
    classes = {names[i]: tuple(group) for i, group in enumerate(groups)}
    kept = {q for group in groups for q in group}
    return Result(machine, reduced, classes, tuple(q for q in machine.states if q not in kept))


@dataclass
class Trace:
    result: Result
    word: str
    position: int = field(default=0, init=False)
    history: list = field(default_factory=list, init=False)

    def __post_init__(self):
        if len(self.word) > 120:
            raise ValueError("Use a word of at most 120 symbols.")
        invalid = set(self.word) - set(self.result.original.alphabet)
        if invalid:
            raise ValueError("Unknown input symbol(s): " + ", ".join(repr(c) for c in sorted(invalid)))
        self.original_state = self.result.original.start
        self.reduced_state = self.result.reduced.start
        self.history = [(0, "ε", self.original_state, self.reduced_state)]

    @property
    def finished(self):
        return self.position == len(self.word)

    @property
    def verdict(self):
        if not self.finished:
            return None
        return self.original_state in self.result.original.final

    def step(self):
        if self.finished:
            return None
        a = self.word[self.position]
        self.original_state = self.result.original.delta[self.original_state][a]
        self.reduced_state = self.result.reduced.delta[self.reduced_state][a]
        self.position += 1
        row = (self.position, a, self.original_state, self.reduced_state)
        self.history.append(row)
        return row


def example():
    return DFA.create(
        ("A", "B", "C", "D"), ("a", "b"),
        {"A": {"a": "B", "b": "C"}, "B": {"a": "A", "b": "D"},
         "C": {"a": "B", "b": "C"}, "D": {"a": "A", "b": "D"}},
        "A", {"C", "D"},
    )
