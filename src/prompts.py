from dataclasses import dataclass, field

from src.git_client import GitContext


@dataclass
class ConventionConfig:
    commit_types: list[str] = field(
        default_factory=lambda: ["feat", "fix", "docs", "refactor", "test", "chore"]
    )
    use_scope: bool = False
    commit_title_max_len: int = 50
    pr_title_max_len: int = 80
    language: str = "ko"
    extra_rules: list[str] = field(default_factory=list)

def build_commit_prompts(
        git_ctx: GitContext,
        sanitized_diff: str,
        convention: ConventionConfig | None = None,
) -> tuple[str, str]:
    """
    반환값: system_prompt, user_prompt
    - 커밋 제목 1줄 필수 (50자 이내, 최대 72자)
    - 본문에는 변경 파일 1~3개 언급 또는 핵심 변경 사항 1~2개 불릿(`- `) 요약 포함
    - 불필요한 인사말이나 코드블럭(```) 없이 순수 커밋 메시지만 출력하도록 작성
    """
    if convention is None:
        convention = ConventionConfig()

    title_format = "<type>(<scope>): <커밋 제목 1줄>" if convention.use_scope else "<type>: <커밋 제목 1줄>"

    sys_prompt = f"""
[역할]
너는 Git 변경 사항을 분석해 실무 규칙에 맞는 커밋 메시지를 작성하는 개발 도우미다.

[출력 형식]
{title_format}

- <변경된 파일 언급 및 핵심 변경 요약 1>
- <핵심 변경 요약 2>

[작성 규칙]
- 사용 가능한 type: {', '.join(convention.commit_types)} 중 1개 선택
- 커밋 제목(첫 줄) 길이: 공백 포함 {convention.commit_title_max_len}자 이내 권장 (최대 72자 절대 초과 금지)
- 커밋 본문: 변경된 파일(1~3개)을 언급하고, 핵심 변경 사항을 '- ' 불릿으로 1~3개 요약
- 작성 언어: {convention.language}
- 인사말, 부연 설명, 코드블록(```) 없이 순수 커밋 메시지만 출력할 것
"""
    if convention.extra_rules:
            sys_prompt += "\n" + "\n".join(convention.extra_rules)

    user_prompt = f"""
[현재 브렌치]
{git_ctx.branch}

[변경된 파일 목록]
{", ".join(git_ctx.changed_files)}

[git diff]
{sanitized_diff}
"""
    return sys_prompt, user_prompt

def build_pr_prompts(
        git_ctx: GitContext,
        sanitized_diff: str,
        convention: ConventionConfig | None = None,
) -> tuple[str, str]:
    """
    반환값: sys_prompt, user_prompt
    """
    if convention is None:
        convention = ConventionConfig()
    title_format = "<type>(<scope>): <PR 제목 1줄>" if convention.use_scope else "<type>: <PR 제목 1줄>"

    sys_prompt = f"""
[역할]
너는 Git 변경 사항을 분석해 실무 규칙에 맞는 PR 메시지를 작성하는 개발 도우미다.

[출력 형식]
{title_format}

## Why
- <왜 기능을 만들었는지>

## What
- <무엇을 만들었는지>

## How to Test
- <어떻게 테스트할 것인지>

[작성 규칙]
- 사용 가능한 type: {', '.join(convention.commit_types)} 중 1개 선택
- PR 제목(첫 줄) 길이: 공백 포함 {convention.pr_title_max_len}자 이내 (절대 초과 금지)
- 본문에 반드시 ## Why, ## What, ## How to Test 섹션 헤더를 순서대로 포함할 것
- 각 섹션마다 최소 1개 이상의 '- ' 불릿을 반드시 포함할 것
- 작성 언어: {convention.language}
- 인사말, 부연 설명, 코드블록(```) 없이 순수 PR 제목과 본문만 출력할 것
"""
    if convention.extra_rules:
        sys_prompt += "\n" + "\n".join(convention.extra_rules)


    user_prompt = f"""
[현재 브렌치]
{git_ctx.branch}

[변경한 파일 목록]
{", ".join(git_ctx.changed_files)}

[변경한 내용]
{sanitized_diff}
"""

    return sys_prompt, user_prompt