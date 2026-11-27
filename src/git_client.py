from dataclasses import dataclass
import subprocess


class GitError(Exception):
    ...

@dataclass
class GitContext:
    branch: str
    status_text: str
    changed_files: list[str]
    diff_text: str
    diff_line_count: int

    @property
    def has_changes(self) -> bool:
        return bool(self.status_text.strip() or self.diff_text.strip())

def run_git_command(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        if result.returncode != 0:
            raise GitError(result.stderr.strip())

        else:
            return result.stdout

    except FileNotFoundError:
        raise GitError("Git이 설치돼 있지 않습니다.")

def collect_git_context(staged_only: bool = False, base_branch: str | None = None) -> GitContext:
    if not run_git_command(["rev-parse", "--is-inside-work-tree"]):
        raise GitError("Git 저장소 에러")

    branch = run_git_command(["branch", "--show-current"]).strip()
    if not branch: branch = "HEAD"


    status_raw = run_git_command(["status", "--short"])
    changed_files = [line.split()[-1] for line in status_raw.splitlines() if line.strip()]

    if base_branch:
        diff_text = run_git_command(["diff", f"{base_branch}...HEAD"]).strip()
        changed_files = run_git_command(["diff", "--name-only", f"{base_branch}...HEAD"]).splitlines()

    elif staged_only:
        diff_text = run_git_command(["diff", "--staged"]).strip()

    else:
        staged_diff = run_git_command(["diff", "--staged"])
        unstaged_diff = run_git_command(["diff"])
        diff_text = f"{staged_diff}\n{unstaged_diff}".strip()
    diff_line_count = len(diff_text.splitlines())

    return GitContext(
        branch=branch,
        status_text=status_raw.strip(),
        changed_files=changed_files,
        diff_text=diff_text,
        diff_line_count=diff_line_count,
    )

