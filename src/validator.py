from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    is_valid: bool
    title: str
    body: str
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

def strip_code_fences(text: str) -> str:
    """
    AI가 감싸는 마크다운 '''markdown...''' 코드블럭 제거
    """
    return text.strip().removeprefix("```markdown").removeprefix("```text").removeprefix("```").removesuffix("```").strip()

exts = (".py", ".md", ".c", ".cpp", ".yml", ".toml", ".json")
def validate_and_format_commit(raw_text: str) -> ValidationResult:
    lines = strip_code_fences(raw_text).strip().splitlines()
    title = lines[0].strip()
    body = "\n".join(lines[1:]).strip()
    warnings = []
    errors = []
    if 50 < len(title) <= 72:
        warnings.append(f"제목 권장 길이 초과(현재 글자 수: {len(title)}자)")
    elif 72 < len(title):
        errors.append(f"제목 길이 초과(현재 글자 수: {len(title)}자)")
        title = title[:72]

    if not body:
        warnings.append("본문 내용이 없습니다.")
    else:
        if not any(ext in body for ext in exts):
            errors.append("본문 내용에 파일명이 포함돼 있지 않습니다.")

        for line in body.splitlines():
            striped_line = line.strip()

            if not striped_line:
                continue

            if not striped_line.startswith("- "):
                errors.append(f"본문에 불릿(-)이 없는 내용이 있습니다.(내용: {striped_line})")

    return ValidationResult(
        is_valid=(not errors),
        title=title,
        body=body,
        warnings=warnings,
        errors=errors
    )

sections = ("## Why", "## What", "## How to Test")
def validate_and_format_pr(raw_text: str) -> ValidationResult:
    lines = strip_code_fences(raw_text).strip().splitlines()
    warnings = []
    errors = []
    title = lines[0].strip()
    body = "\n".join(lines[1:]).strip()

    if len(title) > 80:
        errors.append(f"제목 길이 초과(현재 글자 수: {len(title)}자")

    if not body:
        errors.append("본문 내용이 없습니다.")

    else:
        current_secsion = None
        section_bullets = {}
        for line in body.splitlines():
            striped_line = line.strip()
            for section in sections:
                if section in striped_line:
                    current_secsion = section.removeprefix("## ").strip()

            if striped_line.startswith(("- ", "* ")):
                section_bullets[current_secsion] = section_bullets.get(current_secsion, 0) + 1
            
        for section in sections:
            correct_section = section.removeprefix("## ").strip()
            if section_bullets.get(correct_section, 0) < 1:
                errors.append(f"{correct_section}섹션 내에 볼릿(-)이 없습니다.")

    return ValidationResult(
        is_valid=(not errors),
        title=title,
        body=body,
        warnings=warnings,
        errors=errors,
    )


            