"""Run: python -m unittest -v test_project. No display is needed for these checks."""
import itertools
import random
import unittest
from pathlib import Path

from dfa_minimizer_short import accepts
from dfa_model import DFA, Trace, counterexample, example, minimize
from dfa_gui import App


def reference_partition(machine):
    reachable, queue = {machine.start}, [machine.start]
    for q in queue:
        for a in machine.alphabet:
            target = machine.delta[q][a]
            if target not in reachable:
                reachable.add(target)
                queue.append(target)
    blocks = [reachable - machine.final, reachable & machine.final]
    blocks = [b for b in blocks if b]
    while True:
        owner = {q: i for i, b in enumerate(blocks) for q in b}
        refined = []
        for block in blocks:
            buckets = {}
            for q in block:
                signature = tuple(owner[machine.delta[q][a]] for a in machine.alphabet)
                buckets.setdefault(signature, set()).add(q)
            refined.extend(buckets.values())
        if len(refined) == len(blocks):
            return {frozenset(b) for b in refined}
        blocks = refined


class ModelTests(unittest.TestCase):
    def test_original_algorithm_is_90_lines(self):
        self.assertEqual(len(Path(__file__).with_name("dfa_minimizer_short.py").read_text(encoding="utf-8").splitlines()), 90)

    def test_example_and_word_outcomes(self):
        result = minimize(example())
        self.assertEqual(result.classes, {"G0": ("A", "B"), "G1": ("C", "D")})
        for word, expected in [("", False), ("a", False), ("b", True), ("ab", True), ("ba", False), ("aab", True)]:
            trace = Trace(result, word)
            while not trace.finished:
                trace.step()
            self.assertEqual(trace.verdict, expected)
            self.assertEqual(len(trace.history), len(word) + 1)
            self.assertIsNone(trace.step())

    def test_all_binary_words_through_length_eight(self):
        result = minimize(example())
        for length in range(9):
            for symbols in itertools.product("ab", repeat=length):
                word = "".join(symbols)
                trace = Trace(result, word)
                while not trace.finished:
                    trace.step()
                self.assertEqual(trace.verdict, word.endswith("b"))
                self.assertEqual(trace.reduced_state, "G1" if word.endswith("b") else "G0")

    def test_unreachable_and_reachable_sink(self):
        machine = DFA.create(("s", "f", "dead", "unused"), ("a", "b"),
                             {"s": {"a": "f", "b": "dead"}, "f": {"a": "dead", "b": "dead"},
                              "dead": {"a": "dead", "b": "dead"}, "unused": {"a": "unused", "b": "unused"}},
                             "s", {"f"})
        result = minimize(machine)
        self.assertEqual(result.removed, ("unused",))
        self.assertEqual(len(result.reduced.states), 3)
        self.assertIn("dead", {q for group in result.classes.values() for q in group})

    def test_epsilon_accepted_and_empty_language(self):
        for final in [set(), {"q"}]:
            result = minimize(DFA.create(("q",), ("a",), {"q": {"a": "q"}}, "q", final))
            self.assertEqual(Trace(result, "").verdict, bool(final))

    def test_counterexample_detects_epsilon_and_longer_word(self):
        reject = DFA.create(("q",), ("a",), {"q": {"a": "q"}}, "q", set())
        accept = DFA.create(("q",), ("a",), {"q": {"a": "q"}}, "q", {"q"})
        after_a = DFA.create(("s", "f"), ("a",), {"s": {"a": "f"}, "f": {"a": "f"}}, "s", {"f"})
        self.assertEqual(counterexample(reject, accept), "")
        self.assertEqual(counterexample(reject, after_a), "a")

    def test_invalid_inputs(self):
        valid = example()
        cases = [
            (("A", "A"), ("a",), {"A": {"a": "A"}}, "A", set()),
            (("A",), ("aa",), {"A": {"aa": "A"}}, "A", set()),
            (("A",), ("a",), {"A": {}}, "A", set()),
            (("A",), ("a",), {"A": {"a": "x"}}, "A", set()),
            (valid.states, valid.alphabet, valid.delta, "x", set()),
            (valid.states, valid.alphabet, valid.delta, "A", {"x"}),
        ]
        for args in cases:
            with self.assertRaises(ValueError):
                DFA.create(*args)
        with self.assertRaises(ValueError):
            Trace(minimize(valid), "abx")
        with self.assertRaises(ValueError):
            Trace(minimize(valid), "a" * 121)

    def test_random_machines_against_independent_oracle(self):
        rng = random.Random(24030042)
        for _ in range(120):
            states = tuple(f"q{i}" for i in range(rng.randint(1, 8)))
            alphabet = tuple("abc"[:rng.randint(1, 3)])
            delta = {q: {a: rng.choice(states) for a in alphabet} for q in states}
            machine = DFA.create(states, alphabet, delta, rng.choice(states),
                                 {q for q in states if rng.randrange(2)})
            result = minimize(machine)
            self.assertEqual({frozenset(b) for b in result.classes.values()}, reference_partition(machine))
            for length in range(4):
                for word in itertools.product(alphabet, repeat=length):
                    word = "".join(word)
                    trace = Trace(result, word)
                    while not trace.finished:
                        trace.step()
                    self.assertEqual(trace.verdict, accepts(machine.delta, machine.start, machine.final, word))


class Variable:
    def __init__(self, value=""):
        self.value = value
    def get(self):
        return self.value
    def set(self, value):
        self.value = value


class Widget:
    def __init__(self):
        self.options, self.disabled, self.rows, self.model = {}, False, [], None
    def configure(self, **options):
        self.options.update(options)
    def state(self, value):
        self.disabled = "disabled" in value
    def get_children(self):
        return tuple(range(len(self.rows)))
    def delete(self, *_):
        self.rows.clear()
    def insert(self, *_, values):
        self.rows.append(values)
        return len(self.rows) - 1
    def see(self, _):
        pass
    def set_model(self, value):
        self.model = value
    def highlight(self, state, edge=None):
        self.current, self.edge = state, edge


class Scheduler:
    def __init__(self):
        self.jobs, self.serial = {}, 0
    def after(self, delay, function):
        self.serial += 1
        self.jobs[self.serial] = function
        return self.serial
    def after_cancel(self, key):
        self.jobs.pop(key, None)
    def tick(self):
        key = next(iter(self.jobs))
        self.jobs.pop(key)()


def headless_app(word="aab"):
    app = App.__new__(App)
    app.root, app.timer, app.loading = Scheduler(), None, False
    app.result, app.trace = minimize(example()), None
    app.vars = {"word": Variable(word)}
    for name in ("original", "reduced", "step_button", "play_button", "reset_button",
                 "export_button", "trace_table", "verdict", "status_label"):
        setattr(app, name, Widget())
    app.summary, app.details, app.status = Variable(), Variable(), Variable()
    app._set_classes = lambda value: None
    app.reset_trace()
    return app


class GuiControllerTests(unittest.TestCase):
    """Test event-controller logic with a deterministic scheduler, without a screen."""
    def test_play_finishes_and_stops_timer(self):
        app = headless_app()
        app.toggle_play()
        while app.root.jobs:
            app.root.tick()
        self.assertEqual(app.trace.position, 3)
        self.assertTrue(app.trace.verdict)
        self.assertEqual(app.play_button.options["text"], "Play")
        self.assertTrue(app.step_button.disabled)
        self.assertEqual(len(app.trace_table.rows), 4)

    def test_editing_word_cancels_previous_playback(self):
        app = headless_app()
        app.toggle_play()
        app.vars["word"].set("ba")
        app._word_changed()
        self.assertFalse(app.root.jobs)
        self.assertEqual(app.trace.position, 0)
        self.assertEqual(app.trace.word, "ba")

    def test_input_edit_invalidates_graphs_result_and_export(self):
        app = headless_app()
        app.toggle_play()
        app._invalidate()
        self.assertFalse(app.root.jobs)
        self.assertIsNone(app.result)
        self.assertIsNone(app.trace)
        self.assertIsNone(app.original.model)
        self.assertIn("Inputs changed", app.status.get())
        self.assertTrue(app.export_button.disabled)
        self.assertTrue(app.step_button.disabled)

    def test_empty_and_invalid_words_disable_step(self):
        app = headless_app("")
        self.assertFalse(app.trace.verdict)
        self.assertTrue(app.step_button.disabled)
        app.vars["word"].set("x")
        app.reset_trace()
        self.assertIsNone(app.trace)
        self.assertIn("Unknown", app.verdict.options["text"])
        self.assertTrue(app.play_button.disabled)


if __name__ == "__main__":
    unittest.main()
