import pytest

from ic_python_repo import Change, Rules, RulesError, changes, matches

RULES = Rules({"*": "everyone", "laws/*": "parliament", "laws/tax.py": "economy", "laws/courts/*": "justice"})


def test_changes_names_what_was_added_changed_and_removed():
    assert changes({"a": "1", "b": "1", "c": "1"}, {"a": "1", "b": "2", "d": "1"}) == [
        Change("b", "changed"), Change("c", "removed"), Change("d", "added")]
    assert changes({"a": "1"}, {"a": "1"}) == []


@pytest.mark.parametrize("pattern, path, fits", [
    ("*", "a/b.py", True), ("*", "", True), ("a.py", "a.py", True), ("a.py", "aXpy", False), ("laws/*", "laws/a/b", True),
    ("laws/*", "laws", False), ("*.py", "a/b.py", True), ("*.py", "b.pyc", False), ("a*a", "a", False), ("a*a", "aa", True),
    ("*/*", "eu/tax", True), ("*/*", "tax", False), ("a*b*c", "a1b2c", True), ("a*b*c", "a1c2b", False),
    ("a*bc*c", "abc", False), ("Laws/*", "laws/a", False), ("[a]", "a", False),
])
def test_matches(pattern, path, fits):
    assert matches(pattern, path) is fits


@pytest.mark.parametrize("path, function", [
    ("laws/tax.py", "economy"), ("laws/courts/x.py", "justice"), ("laws/x.py", "parliament"), ("manifest.json", "everyone")])
def test_the_most_specific_rule_decides(path, function):
    assert RULES.function_for(path) == function


def test_the_rules_read_back_in_the_order_they_decide():
    assert list(RULES.as_dict()) == ["laws/tax.py", "laws/courts/*", "laws/*", "*"]


@pytest.mark.parametrize("rules", [{}, {"laws/*": "parliament"}, {"*": ""}, {"*": None}, {"": "x", "*": "y"}, {1: "x", "*": "y"},
                                   ["*"], None])
def test_rules_that_leave_a_file_without_one_are_refused(rules):
    with pytest.raises(RulesError):
        Rules(rules)


def test_judge_asks_each_function_once_of_its_own_changes():
    asked = {}

    def ask(function, group):
        asked[function] = [c.path for c in group]
        return True

    verdict = RULES.judge(changes({}, {"laws/a.py": "1", "laws/b.py": "1", "manifest.json": "1"}), ask)
    assert verdict and verdict.reason == ""
    assert asked == {"parliament": ["laws/a.py", "laws/b.py"], "everyone": ["manifest.json"]}
    assert RULES.judge([], ask)


@pytest.mark.parametrize("answer", [False, None, 0, 1, "", "too few votes", object()])
def test_only_true_allows(answer):
    verdict = RULES.judge([Change("laws/a.py", "added")], lambda function, group: answer)
    assert not verdict and verdict.reason.startswith("laws/a.py: ")


def test_one_refusal_is_enough_and_every_reason_is_given():
    verdict = RULES.judge([Change("laws/tax.py", "changed"), Change("x", "added"), Change("laws/a", "added")],
                          lambda function, group: function == "parliament" or f"{function} says no")
    assert not verdict and verdict.reason == "laws/tax.py: economy says no; x: everyone says no"
