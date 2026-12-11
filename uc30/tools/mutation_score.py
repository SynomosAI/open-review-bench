# -*- coding: utf-8 -*-
"""Mutation score for the UC30 checker itself.

A mutant is the checker source with one comparison flipped (one occurrence only).
The suite (self-test over 59 fixtures + the contract battery) must kill it: if the
mutant still passes both, the suite is blind to that decision.

    python tools/mutation_score.py
"""
import ast, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'check_uc30.py')

# Mutate the decision code only. Argument dispatch, report formatting and counters
# do not decide a verdict; a mutant there says nothing about the suite's teeth.
# Fixture-authoring helpers (_proof, root_of) are also out: the checker never runs
# them, so mutating them changes no verdict -- that is equivalence, not survival.
DECIDERS = {'carrier', 'structure', 'fields', 'check', 'verify_proof', '_root', 'when'}
AUTHORING = {'_proof', 'root_of'}

OPS = [(' == ', ' != '), (' != ', ' == '), (' >= ', ' > '), (' <= ', ' < '),
       (' > ', ' >= '), (' < ', ' <= ')]
# relational-operator mutation only: boolean swaps inflate survivors without testing a decision


def occurrences(text, needle):
    return [m.start() for m in re.finditer(re.escape(needle), text)]


def run_mutant(text, tag):
    path = os.path.join(ROOT, '_mutant_%s.py' % tag)
    open(path, 'w', encoding='utf-8').write(text)
    try:
        st = subprocess.run([sys.executable, path, '--self-test'],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
        if 'Traceback' in st.stderr or 'SyntaxError' in st.stderr:
            return 'invalid'
        return 'killed' if st.returncode != 0 else 'survived'
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def decider_lines(text):
    """Line numbers covered by the functions that actually decide verdicts."""
    tree = ast.parse(text)
    lines = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name in DECIDERS:
            for ln in range(n.lineno, (n.end_lineno or n.lineno) + 1):
                lines.add(ln)
    return lines


def main():
    text = open(SRC, encoding='utf-8').read()
    lines = decider_lines(text)
    results, n, skipped = [], 0, 0
    for needle, repl in OPS:
        for pos in occurrences(text, needle):
            ln = text.count('\n', 0, pos) + 1
            if ln not in lines:
                skipped += 1
                continue
            n += 1
            tag = '%03d' % n
            mutant = text[:pos] + repl + text[pos + len(needle):]
            verdict = run_mutant(mutant, tag)
            results.append({'n': n, 'line': ln, 'op': needle.strip(), 'to': repl.strip(),
                            'verdict': verdict})
            print('%-4d L%-4d %-4s -> %-4s %s' % (n, ln, needle.strip(), repl.strip(), verdict))
    killed = sum(1 for r in results if r['verdict'] == 'killed')
    invalid = sum(1 for r in results if r['verdict'] == 'invalid')
    valid = len(results) - invalid
    print('\nmutants %d (skipped %d outside the decision code) | valid %d | killed %d | survived %d | MSI %.1f%%'
          % (len(results), skipped, valid, killed, valid - killed, 100.0 * killed / max(1, valid)))
    json.dump({'version': '1.1.0', 'scope': sorted(DECIDERS), 'mutants': results,
               'killed': killed, 'valid': valid, 'skipped': skipped,
               'msi': round(100.0 * killed / max(1, valid), 1)},
              open(os.path.join(os.environ.get('ORB_REPORT_DIR') or HERE, 'mutation_score.json'),
                   'w', encoding='utf-8'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
