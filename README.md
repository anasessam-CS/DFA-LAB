# DFA Lab

### Aggregation-based DFA minimization with an interactive Python GUI

![DFA Lab example: four original states form two equivalent classes](assets/dfa-example.svg)

A desktop application for building, minimizing and simulating **complete deterministic finite automata**. Edit a transition table, compare the original and reduced automata, and follow a word through both machines one symbol at a time.

The minimization algorithm is kept in its original **90-line Python file**. The GUI, validation and simulation code live in separate modules.

[Quick start](#quick-start) · [How to use](#how-to-use) · [Example](#included-example) · [Algorithm](#research-and-algorithm) · [Tests](#testing) · [بالعربي](README_AR.md)

## Features

- **Editable DFA input:** states, alphabet, start state, accepting states and a transition table with selectable targets.
- **Side-by-side visualization:** original and reduced state graphs, with colors showing equivalence classes.
- **Word simulation:** Step, Play/Pause and Reset controls, plus a table of both machines' states after each symbol.
- **Visible state roles:** an incoming arrow marks the start state, double rings mark accepting states, and a gold outline marks the current state.
- **Reachability preprocessing:** unreachable states are removed before equivalent states are merged.
- **Exact language verification:** product-graph exploration checks the original and reduced automata for a distinguishing word.
- **JSON reports:** export the automata, merged classes, removed states and current trace.
- **Standard-library implementation:** no third-party Python packages are required.

## Quick start

### Requirements

- Python **3.10 or newer**.
- Tkinter available in the selected Python installation.
- A desktop session for opening the GUI.

From the project directory, run:

~~~bash
python dfa_gui.py
~~~

On Windows, you can also double-click **run_gui.bat**.

To check whether Tkinter is available:

~~~bash
python -m tkinter
~~~

This should open a small demonstration window. If Tkinter is missing, use a Python distribution that includes Tcl/Tk. In VS Code, select that installation through **Python: Select Interpreter**.

The application loads the four-state example automatically. You can start tracing immediately.

## How to use

### Minimize a custom DFA

1. Enter state names and input symbols, separated by commas or spaces.
2. Select **Build / update transition table**.
3. Choose the start state and enter the accepting states.
4. Double-click a target cell in the table and choose its destination.
5. Select **MINIMIZE DFA**.

New transition cells default to **self-loops**. Update them to match your intended automaton before minimizing. Valid existing transitions are preserved when rebuilding the table.

Changing the inputs invalidates the previous result. The graphs and export action are refreshed only after a successful minimization.

### Simulate a word

Enter a word in **Word**, then use:

| Control | Behavior |
|---|---|
| Step | Read one symbol in both automata |
| Play / Pause | Start or pause automatic stepping |
| Reset | Return to the start states with the same word |
| Empty input | Test the empty word, ε |

The trace table records the step number, symbol read, original state and reduced state. After the last symbol, the application displays **ACCEPT** or **REJECT**.

Editing the word during playback cancels the previous timer and starts a fresh trace. Symbols outside the alphabet are reported.

### Export a report

Select **Export report** to save a JSON file containing:

- The original and reduced automata.
- Equivalence classes and removed unreachable states.
- The language-verification result.
- The current word and trace, if valid.

See [examples/example_report.json](examples/example_report.json) for a generated report of the included example after reading aab.

## Included example

The default DFA recognizes words over **{a, b} that end in b**.

Start state: **A**. Accepting states: **C, D**.

| State | Input a | Input b | Accepting |
|---|---|---|---|
| A | B | C | No |
| B | A | D | No |
| C | B | C | Yes |
| D | A | D | Yes |

The minimizer produces:

| Reduced state | Original states | Input a | Input b | Accepting |
|---|---|---|---|---|
| G0 | A, B | G0 | G1 | No |
| G1 | C, D | G0 | G1 | Yes |

**Result: 4 states become 2, with the same accepted language.** G0 is the new start state.

| Input | Original DFA | Reduced DFA |
|---|---|---|
| ε | REJECT | REJECT |
| a | REJECT | REJECT |
| b | ACCEPT | ACCEPT |
| ab | ACCEPT | ACCEPT |
| ba | REJECT | REJECT |
| aab | ACCEPT | ACCEPT |

For aab, the original machine follows **A → B → A → C**, while the reduced machine follows **G0 → G0 → G0 → G1**.

The illustration at the top shows this example's reduced automaton.

## Research and algorithm

This educational implementation is based on:

> Johanna Björklund and Loek Cleophas.  
> **Aggregation-based minimization of finite state automata.**  
> *Acta Informatica* 58, 177–194 (2021), Springer.  
> First published online: 6 January 2020.  
> DOI: [10.1007/s00236-019-00363-5](https://doi.org/10.1007/s00236-019-00363-5)

The project specializes **Algorithms 1 and 2** to complete DFAs.

### Main idea

For every state pair, the algorithm records the successor pairs that must agree for the states to be equivalent:

1. Identical states initialize to TRUE.
2. States with different accepting status initialize to FALSE.
3. Recursive substitution resolves the remaining dependencies.
4. Each resulting equivalence class becomes a quotient state.

For the deterministic specialization, the formulas contain conjunctions:

| Concept | Python representation |
|---|---|
| Required successor pairs | A frozenset of state-pair variables |
| TRUE | An empty frozenset |
| FALSE | None |
| Substitution | The sigma dictionary and apply function |
| Recursive dependency resolution | The equiv function |

### Scope

The paper addresses finite automata more generally. This project implements the **complete DFA case**, with conjunction-only formulas.

For complete DFAs, state equivalence yields the minimal reachable quotient. For NFAs, a bisimulation quotient need not be a globally smallest language-equivalent NFA. This project does not implement general NFA formulas or claim the optimized runtime bound analyzed in the paper.

The **90-line count applies only to the algorithm file**, including its comments, blank lines and console example. The GUI and supporting modules are additional code.

## Project structure

| Path | Purpose |
|---|---|
| [dfa_gui.py](dfa_gui.py) | Tkinter interface, graph drawing, playback controls and JSON export |
| [dfa_model.py](dfa_model.py) | Input validation, algorithm integration, language comparison and word tracing |
| [dfa_minimizer_short.py](dfa_minimizer_short.py) | Original 90-line algorithm and console example |
| [test_project.py](test_project.py) | Model and GUI-controller tests |
| [run_gui.bat](run_gui.bat) | Windows launcher |
| [README_AR.md](README_AR.md) | Arabic setup and discussion guide |
| [VALIDATION.txt](VALIDATION.txt) | Recorded validation details |
| [examples/example_report.json](examples/example_report.json) | Generated sample result and trace |
| [assets/dfa-example.svg](assets/dfa-example.svg) | Diagram of the included reduced DFA |
| [CITATION.cff](CITATION.cff) | Software attribution and preferred research citation |

### Execution flow

~~~mermaid
flowchart TD
    UI["Tkinter GUI"] --> MODEL["Validation and model"]
    MODEL --> CORE["90-line minimizer"]
    CORE --> RESULT["Equivalence classes and quotient"]
    RESULT --> CHECK["Exact language comparison"]
    CHECK --> VIEW["Graphs and word tracing"]
~~~

The GUI imports the original algorithm through the model layer. It does not replace it with a different minimization implementation.

## Testing

Run from the project directory:

~~~bash
python -m unittest -v test_project
~~~

The current suite contains **12 tests**, including:

| Check | Coverage |
|---|---|
| Default example | Expected equivalence classes and word decisions |
| Word simulation | All 511 binary words of lengths 0–8 |
| Independent minimization oracle | 120 seeded random complete DFAs, with 1–8 states |
| Edge cases | Empty word, empty language, accepting start state, unreachable states and a reachable rejecting sink |
| Input validation | Duplicate states, invalid alphabet, incomplete transitions, unknown targets and invalid words |
| Controller behavior | Playback completion, timer cancellation, stale-result invalidation and disabled controls |
| Algorithm size | The original algorithm remains 90 physical lines |

Random seed: **24030042**.

The tests compare the partitions with an independently implemented refinement oracle. At runtime, the application also performs an exact product-graph language check.

The automated suite can run without opening a window, but Tkinter must still be installed. Controller tests use a deterministic scheduler. They do not validate native desktop rendering.

## Limits

| Input | Supported range |
|---|---|
| States | 1–8 |
| State-name length | 1–8 characters, without spaces |
| Alphabet | 1–4 distinct single-character symbols |
| Input word | Up to 120 symbols |
| Automaton type | Complete DFA |

A reachable rejecting sink is retained when needed to keep the DFA complete. A reduction in the displayed state count may combine unreachable-state removal with equivalence-class merging.

Dense graphs can have crossing edges. The transition table remains the precise reference.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Tkinter is missing | Run python -m tkinter and select a Python installation with Tcl/Tk |
| The window cannot open | Run in a desktop session, rather than a headless terminal |
| A local module cannot be imported | Keep the three application Python files together and run from the project directory |
| States or alphabet changed | Rebuild the transition table before minimizing |
| An input symbol is rejected | Use only symbols in the configured alphabet |
| The old result disappears after editing | This prevents a stale result from being shown for new inputs |

## Author

**Anas Essam Mohamed**  
CS311 educational research implementation.

Research credit belongs to Johanna Björklund and Loek Cleophas for the cited paper and algorithms.
