"""Review tracked paths before publication. Run at the Git repository root."""
from pathlib import PurePosixPath
import subprocess


PUBLIC_KEYS = frozenset({"arthur-answer-key.md", "arthur.rubric.md"})
LOCAL_FILES = {
    "judge-private.json", "plan.json", "plan.sha256", "collection.txt", "report.md",
    "cards.json", "oracle_cards", "rulings", "cr", "results.json", "agreement.txt",
    "credentials.json", "secrets.json", "second.json", "second.txt",
}
LOCAL_DIRS = {
    "logs", "grades", "responses", "manual", "private", "local", "outputs",
    "runs", "results", ".venv", "__pycache__", ".uv-cache",
}
LOCAL_SUFFIXES = (
    ".rubric.md", "-answer-key.md", ".eval", ".eval.json", ".jsonl", ".gz", ".pem",
    ".key", ".zip", ".log", ".p12", ".pfx", ".kdbx", ".credentials.json", ".pyc",
)


def private(name):
    if name in PUBLIC_KEYS:
        return False
    path = PurePosixPath(name.casefold())
    return (path.name in LOCAL_FILES
            or path.name.startswith((".env", "magiccomprules")) and path.name != ".env.example"
            or path.name.endswith(LOCAL_SUFFIXES)
            or any(d in LOCAL_DIRS or d.startswith("audit") for d in path.parts[:-1]))


def check(files):
    missing = PUBLIC_KEYS.difference(files)
    if missing:
        raise ValueError("The release requires both grading files. Missing " + ", ".join(sorted(missing)))
    flagged = sorted(f for f in files if private(f))
    if flagged:
        raise ValueError("Review these paths before publishing\n" + "\n".join(flagged))


def main():
    data = subprocess.check_output(["git", "ls-files", "-z", "--cached"])
    files = {s.decode("utf-8", "surrogateescape") for s in data.split(b"\0") if s}
    try:
        check(files)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    print(f"Checked {len(files)} tracked paths, including both Arthur grading files.")
    print("Review the staged diff for sensitive content, too.")


if __name__ == "__main__":
    main()
