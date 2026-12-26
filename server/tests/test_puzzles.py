import copy

import pytest
from conftest import SOLVED, needs_equix

from app.puzzles import PUZZLES, answer_is_valid

NAMES = [pytest.param(n, marks=needs_equix) if n == "equix" else n for n in SOLVED]


def check(name, answer):
    return answer_is_valid(PUZZLES[name], bytes.fromhex(answer["seed"]), answer["nonces"], answer["proofs"])


def test_settings_match_the_browser_page():
    assert set(SOLVED) == {name for name in PUZZLES if name != "easy"}
    for name, solved in SOLVED.items():
        assert (PUZZLES[name].parts, PUZZLES[name].target) == (solved["parts"], solved["target"])


@pytest.mark.parametrize("name", NAMES)
def test_accepts_answers_from_the_browser_solver(name):
    assert all(check(name, answer) for answer in SOLVED[name]["answers"])


@pytest.mark.parametrize("name", NAMES)
def test_rejects_changed_answers(name):
    good, other = SOLVED[name]["answers"][:2]
    assert not check(name, good | {"seed": other["seed"]})
    for part in (0, len(good["nonces"]) - 1):  # one wrong part is enough, first or last
        bad = copy.deepcopy(good)
        bad["nonces"][part] += 1
        assert not check(name, bad)
        if good["proofs"]:
            bad = copy.deepcopy(good)
            bad["proofs"][part] = other["proofs"][part]
            assert not check(name, bad)
    assert not check(name, good | {"nonces": good["nonces"][:-1]})
    assert not check(name, good | {"nonces": [-1] * len(good["nonces"])})
    assert not check(name, good | {"nonces": [2**32] * len(good["nonces"])})


@pytest.mark.parametrize("name", [n for n in NAMES if not (isinstance(n, str) and n.startswith("sha256"))])
@pytest.mark.parametrize("junk", ["", "!", "A", "0", " ", "é", "="])
def test_rejects_junk_proofs(name, junk):
    good = SOLVED[name]["answers"][0]
    length = len(good["proofs"][0])
    for proof in (junk, (junk * length)[:length]):
        assert not check(name, good | {"proofs": [proof] * len(good["proofs"])})


@needs_equix
def test_equix_checker_restarts_after_a_crash():
    from app import puzzles

    good = SOLVED["equix"]["answers"][0]
    assert check("equix", good)
    puzzles._equix._node.kill()
    puzzles._equix._node.wait()
    assert check("equix", good)
