
from dataclasses import dataclass, field
import re


@dataclass
class SafeModePolicy:
    enabled: bool = False
    max_files: int = 10
    max_lines: int = 200
    mask_secrets: bool = True
    exclude_files: list[str] = field(
        default_factory=lambda: [".env", "uv.lock", "package-lock.json", ".pem", ".key"]
    )

@dataclass
class SanitizeResult:
    sanitized_diff: str
    masked_count: int
    truncated_files: bool
    truncated_lines: bool
    original_line_count: int
    final_line_count: int
    exclude_files_count: int

MASK_PATTERN = [
    (re.compile(r"01[016789]-\d{3,4}-\d{4}"), "[REDACTED_PHONE]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "[REDACTED_EMAIL]"),
    (re.compile(r"sk-cody-live-[A-Za-z0-9_-]{20,}"), "[REDACTED_AI_API_KEY]"),
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]{10,}"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r'(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*["\']([^"\']+)["\']'), r'\1="[REDACTED]"'),
    ]

def mask_sensitive_data(text: str) -> tuple[str, int]:
    """
    민감정보를 가리기 위해 사용합니다.
    text를 넣으면 민감 정보가 가려진 text와 변경된 횟수를 반환합니다.
    """
    total_count = 0
    for pattern, redacted in MASK_PATTERN:
        text, count = re.subn(pattern, redacted, text)
        total_count += count

    return text, total_count

def limit_diff_size(diff_text: str, max_files: int = 10, max_lines: int = 200, exclude_files: list[str] | None = None) -> tuple[str, bool, bool, int]:
    """
    diff_text를 받으면 파일 수와 줄 수를 기준으로 제한합니다.
    제한된 diff_text와 파일 제한됐는지, 줄이 제한됐는지를 반환합니다.
    파일수와 줄 수가 제한됐으면 True 제한이 안됐으면 False를 반환합니다.
    """
    lines = diff_text.splitlines()
    truncated_files = False
    truncated_lines = False
    file_count = 0
    exclude_files_count = 0
    kept_lines = []
    skip_current_file = False
    
    for line in lines:
        if line.startswith("diff --git"):

            if exclude_files and any(pattern in line for pattern in exclude_files):
                exclude_files_count += 1
                skip_current_file = True
                continue

            skip_current_file = False
            file_count += 1
            if file_count > max_files:
                truncated_files = True
                break

        if skip_current_file:
            continue

        kept_lines.append(line)

    if len(kept_lines) > max_lines:
        kept_lines = kept_lines[:max_lines]
        truncated_lines = True

    data = "\n".join(kept_lines)
    return data, truncated_files, truncated_lines, exclude_files_count

def apply_safe_mode(diff_text: str, policy: SafeModePolicy) -> SanitizeResult:
    original_line_count = len(diff_text.splitlines())
    truncated_files = False
    truncated_lines = False
    masked_count = 0
    exclude_files_count = 0

    if policy.enabled:
        diff_text, truncated_files, truncated_lines, exclude_files_count = limit_diff_size(diff_text, policy.max_files, policy.max_lines, policy.exclude_files)

        if policy.mask_secrets:
            diff_text, masked_count = mask_sensitive_data(diff_text)
    final_line_count = len(diff_text.splitlines())

    return SanitizeResult(
        sanitized_diff=diff_text,
        masked_count=masked_count,
        truncated_files=truncated_files,
        truncated_lines=truncated_lines,
        original_line_count=original_line_count,
        final_line_count=final_line_count,
        exclude_files_count=exclude_files_count,
    )