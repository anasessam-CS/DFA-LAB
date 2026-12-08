"""DFA specialization of Algorithms 1–2, Björklund & Cleophas (2021).
DOI: 10.1007/s00236-019-00363-5. Python 3.10+, no external libraries.
A frozenset represents AND of pair variables; empty = TRUE, None = FALSE.
Input must be a complete DFA. Unreachable states are removed first.
"""


def minimize_dfa(states, alphabet, delta, start, final):
    states, alphabet, final = set(states), tuple(alphabet), set(final)
    assert alphabet and start in states and final <= states
    assert all(delta[q][a] in states for q in states for a in alphabet)
    reachable, queue = {start}, [start]
    for q in queue:
        for a in alphabet:
            target = delta[q][a]
            if target not in reachable:
                reachable.add(target)
                queue.append(target)
    states = sorted(reachable)
    pairs = [(p, q) for p in states for q in states]
    rhs = {x: frozenset((delta[x[0]][a], delta[x[1]][a])
                       for a in alphabet) for x in pairs}
    sigma = {}
    for p, q in pairs:
        if p == q:
            sigma[p, q] = frozenset()
        elif (p in final) != (q in final):
            sigma[p, q] = None

    def apply(expression):
        if expression is None:
            return None
        result = set()
        for variable in expression:
            value = sigma.get(variable, frozenset({variable}))
            if value is None:
                return None
            result.update(value)
        return frozenset(result)

    def equiv(x, active):
        expression = apply(rhs[x])
        while expression is not None and expression - active:
            child = min(expression - active)
            equiv(child, active | {child})
            expression = apply(rhs[x])
        replacement = None if expression is None else expression - {x}
        for key, value in list(sigma.items()):
            if value is not None and x in value:
                sigma[key] = None if replacement is None else (value - {x}) | replacement
        sigma[x] = replacement

    for x in pairs:
        if x not in sigma:
            equiv(x, {x})
    assert all(value is None or not value for value in sigma.values())
    remaining, groups = set(states), []
    while remaining:
        p = min(remaining)
        group = {q for q in remaining if sigma[p, q] == frozenset()}
        groups.append(sorted(group))
        remaining -= group
    block = {q: i for i, group in enumerate(groups) for q in group}
    new_delta = {i: {a: block[delta[group[0]][a]] for a in alphabet}
                 for i, group in enumerate(groups)}
    new_final = {block[q] for q in final if q in block}
    return groups, new_delta, block[start], new_final


def accepts(delta, start, final, word):
    state = start
    for symbol in word:
        state = delta[state][symbol]
    return state in final


if __name__ == "__main__":
    states, alphabet = ["A", "B", "C", "D"], ["a", "b"]
    delta = {"A": {"a": "B", "b": "C"}, "B": {"a": "A", "b": "D"},
             "C": {"a": "B", "b": "C"}, "D": {"a": "A", "b": "D"}}
    start, final = "A", {"C", "D"}
    groups, reduced, new_start, new_final = minimize_dfa(states, alphabet, delta, start, final)
    print("Merged groups:", groups)
    print("States:", len(states), "->", len(groups))
    print("New transitions:", reduced)
    for word in ["", "a", "b", "ab", "ba", "aab"]:
        before = accepts(delta, start, final, word)
        after = accepts(reduced, new_start, new_final, word)
        assert before == after
        print(repr(word), "ACCEPT" if after else "REJECT")
