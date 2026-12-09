"""Validate commit subjects against the Conventional Commits format."""

import re
import sys
from pathlib import Path

CONVENTIONAL_COMMIT = re.compile(
    r"^(build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)"
    r"(\([a-z0-9._/-]+\))?!?: .{1,72}$"
)


def main() -> int:
    """Return a nonzero status when the commit subject is invalid."""
    if len(sys.argv) != 2:
        print("Usage: check_commit_message.py <commit-message-file>", file=sys.stderr)
        return 2
    subject = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()[0]
    if CONVENTIONAL_COMMIT.fullmatch(subject):
        return 0
    print(
        "Commit subject must follow Conventional Commits, for example "
        "'feat(web): add sample export'.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
