"""Who may change which files: the difference between two versions of a set of files, and the rule each file falls under.

A program that keeps its code as data, as a canister that installs its own rules does, has to say who may change what: a
constitution takes more than a bylaw. This library answers which files change and which rule each one falls under, and asks
your function of each rule. It stores nothing, fetches nothing, decides nothing and imports nothing::

    from ic_python_repo import Rules, changes

    rules = Rules({"laws/*": "by_parliament", "*": "by_everyone"})
    verdict = rules.judge(changes(installed, proposed), ask)
    if not verdict:
        raise PermissionError(verdict.reason)

``installed`` and ``proposed`` map each path to a digest of its content, any text that differs when the content does.
``ask(function, changes)`` gets the name a rule gives and the changes that fall under it, and returns ``True`` to allow
them; anything else, ``False``, ``None`` or a reason as text, refuses them.

**Ask with the installed version, never the proposed one**: a proposal that brings its own rules would allow itself.
"""

ADDED, CHANGED, REMOVED = "added", "changed", "removed"
EVERYTHING = "*"


class RulesError(ValueError):
    """Rules that cannot be followed: none for the files that no other rule names, or not patterns and names."""


class Change:
    """One file that differs: its ``path`` and ``kind`` (``added``, ``changed`` or ``removed``)."""

    __slots__ = ("path", "kind")

    def __init__(self, path, kind):
        self.path, self.kind = path, kind

    def __eq__(self, other):
        return isinstance(other, Change) and (self.path, self.kind) == (other.path, other.kind)

    def __hash__(self):
        return hash((self.path, self.kind))

    def __repr__(self):
        return f"Change({self.path!r}, {self.kind!r})"


class Verdict:
    """What the rules say of a set of changes: true when every rule asked allowed them. ``asked`` maps each function to
    its changes, and ``refused`` each that refused to its reason."""

    __slots__ = ("asked", "refused")

    def __init__(self, asked, refused):
        self.asked, self.refused = asked, refused

    def __bool__(self):
        return not self.refused

    @property
    def reason(self):
        """Why the changes are refused, for people; empty when they are allowed."""
        return "; ".join(f"{', '.join(c.path for c in self.asked[name])}: {why}" for name, why in self.refused.items())


def changes(installed, proposed):
    """The files that differ between two versions, by path. A file that moved is one removed and one added."""
    found = []
    for path in sorted(set(installed) | set(proposed)):
        if path not in proposed:
            found.append(Change(path, REMOVED))
        elif path not in installed:
            found.append(Change(path, ADDED))
        elif installed[path] != proposed[path]:
            found.append(Change(path, CHANGED))
    return found


def matches(pattern, path):
    """Whether ``path`` fits ``pattern``, where ``*`` stands for any text, ``/`` included. Case counts."""
    first, *rest = pattern.split("*")
    if not rest:
        return path == pattern
    if not path.startswith(first):
        return False
    at, last = len(first), rest.pop()
    for part in rest:
        found = path.find(part, at)
        if found < 0:
            return False
        at = found + len(part)
    return len(path) - at >= len(last) and path.endswith(last)


class Rules:
    """``{pattern: function}``: the function to ask of the files that fit the pattern.

    The most specific pattern decides, whatever the order: a path without ``*`` before any pattern, then the one with
    more characters besides ``*``, then the first by alphabet. ``*`` alone is required: it is the rule of every file no
    other names, so that no file is without one."""

    def __init__(self, rules):
        if not hasattr(rules, "items"):
            raise RulesError("rules are a mapping of patterns to function names")
        rules = dict(rules.items())
        for pattern, function in rules.items():
            if not (isinstance(pattern, str) and pattern and isinstance(function, str) and function):
                raise RulesError(f"{pattern!r}: {function!r} is not a pattern and the name of a function")
        if EVERYTHING not in rules:
            raise RulesError(f"no rule for {EVERYTHING!r}: a file that no pattern names would have none")
        self._rules = sorted(rules.items(), key=lambda r: ("*" in r[0], -len(r[0].replace("*", "")), r[0]))

    def as_dict(self):
        """The rules, the most specific first."""
        return dict(self._rules)

    def function_for(self, path):
        """The name of the function that decides on ``path``."""
        return next(function for pattern, function in self._rules if matches(pattern, path))

    def functions(self):
        """The name of every function the rules may ask."""
        return sorted({function for _, function in self._rules})

    def group(self, changed):
        """``{function: [changes]}``: the changes each function decides on."""
        groups = {}
        for change in changed:
            groups.setdefault(self.function_for(change.path), []).append(change)
        return groups

    def judge(self, changed, ask):
        """Ask ``ask(function, changes)`` for every function the changes fall under: the ``Verdict``. Every function is
        asked, so that a refusal names all that is wrong. No changes, nothing to refuse."""
        asked, refused = self.group(changed), {}
        for function, group in asked.items():
            answer = ask(function, group)
            if answer is not True:
                refused[function] = answer if isinstance(answer, str) and answer else f"{function} does not allow it"
        return Verdict(asked, refused)
