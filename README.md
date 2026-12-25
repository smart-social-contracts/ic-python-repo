# ic-python-repo

Who may change which files, for code that a program keeps as data.

GitHub has CODEOWNERS and GitLab approval rules: a change to a critical folder needs its owners. A canister that installs its
own code by a vote needs the same, inside the canister. This library is that part and no more: it compares two versions,
finds the rule each changed file falls under, and asks your function. It is one file of pure Python with no dependencies.

```python
from ic_python_repo import Rules, changes

rules = Rules({
    "laws/*": "by_parliament",
    "laws/courts.py": "by_two_thirds",
    "*": "by_everyone",            # required: every file no other pattern names
})
verdict = rules.judge(changes(installed, proposed), ask)
if not verdict:
    raise PermissionError(verdict.reason)
```

- `installed` and `proposed` map each path to a digest of its content.
- `ask(function, changes)` runs your function of that name and returns `True` to allow. Anything else refuses, and a text is
  given as the reason. Every function the changes fall under must allow them.
- The most specific pattern decides, whatever the order. `*` stands for any text, `/` included.

**Take the rules and the functions from the version that is installed, never from the proposed one.** A proposal that brought
its own rules would allow itself. For the same reason, the files that hold the rules need a rule too.

It does not store versions, download files or count votes. [Realms GOS](https://github.com/smart-social-contracts/realms-gos)
uses it to let a realm's codex say which of its laws Parliament may change and which take a vote of all members.

## Tests

```bash
pip install -e . pytest && pytest
```
