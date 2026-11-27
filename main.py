
import argparse
from pathlib import Path
import sys

import yaml

from src.ai_client import AIClientError, AIRequestConfig, gen_completion
from src.git_client import GitError, collect_git_context
from src.prompts import ConventionConfig, build_commit_prompts, build_pr_prompts
from src.sanitizer import SafeModePolicy, apply_safe_mode
from src.validator import validate_and_format_commit, validate_and_format_pr


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)

    common.add_argument("--model", default="gpt-5.4-mini", help="사용할 AI Model")
    common.add_argument("--temperature", type=float, default=0.2, help="생성 무작위성")
    common.add_argument(
        "--max-tokens",
        type=int,
        default=600,
        help="최대 출력 토큰 수 (너무 작으면 출력 절단·컨텍스트 손실 발생 주의; commit 300~500 / pr 600~1200 권장)",
    )
    common.add_argument("--timeout", type=float, default=30.0, help="응답 대기 시간")
    common.add_argument("--safe-mode", action=argparse.BooleanOptionalAction, default=True, help="민감정보 마스킹 및 diff 크기 제한(기본값 켜짐 / 끄려면 --no-safe-mode)")
    common.add_argument("--max-files", type=int, default=10, help="최대 변경 파일 수")
    common.add_argument("--max-lines", type=int, default=200, help="최대 변경 라인 수")
    common.add_argument("--config", default="./.ai-gitgen.yml", help="추가 설정")

    parser = argparse.ArgumentParser(description="AI기반 Git 자동 커밋, PR 생성기")

    subparsers = parser.add_subparsers(dest="command", required=True)
    commit_parser = subparsers.add_parser("commit", parents=[common], help="Commit message gen")
    commit_parser.add_argument("--staged", action="store_true", help="staged 변경 사항만 대상")

    pr_parser = subparsers.add_parser("pr", parents=[common], help="PR message gen")
    pr_parser.add_argument("--base", default=None, help="비교할 기준 브렌치 (예: main)")

    return parser

def load_convention(config_path: str | None) -> ConventionConfig | None:
    if not config_path:
        return None

    path = Path(config_path)
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
        return ConventionConfig(**raw)

def main() -> int:
    args = build_parser().parse_args()
    convention = load_convention(args.config or None)

    try:
        if args.command == "commit":
            git_ctx = collect_git_context(staged_only=args.staged)
        elif args.command == "pr":
            git_ctx = collect_git_context(base_branch=args.base)
    except GitError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    if not git_ctx.has_changes:
        print(f"[INFO] 변경 사항이 없습니다.")
        return 0

    if args.command == "pr":
        print(f"[INFO] 현재 브렌치: {git_ctx.branch}")
    print(f"[INFO] Git Status 수집 완료. {len(git_ctx.changed_files)}개 파일 변경 감지")
    print(f"[INFO] Git diff 수집 완료. {git_ctx.diff_line_count}줄 ")

    policy = SafeModePolicy(enabled=args.safe_mode, max_files=args.max_files, max_lines=args.max_lines)
    sanitize_res = apply_safe_mode(git_ctx.diff_text, policy=policy)
    if args.safe_mode:
        print(f"[INFO] 마스크 처리된 횟수: {sanitize_res.masked_count}회")
        print(f"[INFO] 최종 적용 라인: {sanitize_res.final_line_count}줄")
        print(f"[INFO] 제외된 파일 수: {sanitize_res.exclude_files_count}개")


    if args.command == "commit":
        sys_prompt, user_prompt = build_commit_prompts(git_ctx=git_ctx, sanitized_diff=sanitize_res.sanitized_diff, convention=convention if args.config else None)
    elif args.command == "pr":
        sys_prompt, user_prompt = build_pr_prompts(git_ctx=git_ctx, sanitized_diff=sanitize_res.sanitized_diff, convention=convention if args.config else None )

    config = AIRequestConfig(
        model=args.model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        timeout=args.timeout,
    )

    call_count = 0
    max_calls = 3

    while call_count < max_calls:
        try:
            print("[INFO] AI API 요청 중...") if call_count == 0 else print(f"[INFO] AI API 요청중...{call_count+1}회")
            ai_res = gen_completion(sys_prompt=sys_prompt, user_prompt=user_prompt, config=config)
            call_count += 1
        except AIClientError as e:
            print(f"[ERROR] {e}", file=sys.stderr)
            return 1

        if args.command == "commit":
            result = validate_and_format_commit(raw_text=ai_res.content, changed_files=git_ctx.changed_files)
        elif args.command == "pr":
            result = validate_and_format_pr(raw_text=ai_res.content)

        # max_tokens 상한 도달로 출력이 중간에 잘린 경우(finish_reason == "length") 절단 경고 기록
        if ai_res.finish_reason == "length":
            result.warnings.append(
                f"응답이 max_tokens({config.max_tokens}) 상한에 도달해 출력이 절단되었습니다(finish_reason=length). "
                "후반부 컨텍스트(본문/How to Test 등)가 손실되었을 수 있으므로 --max-tokens 값을 늘려 재실행하세요."
            )

        if result.is_valid:
            break

        if call_count < max_calls:
            user_prompt = (
                user_prompt
                + "\n\n[이전 출력 검증 오류 - 아래 문제를 반드시 수정해서 다시 작성할 것]\n"
                + "\n".join(f"- {err}" for err in result.errors)
            )

    print(f"[DONE] 생성 완료 (AI API 호출 횟수: {call_count}회) \n")

    if args.command == "commit":
        print("--- Commit Message ---")
        print(result.title)
        if result.body:
            print("\n" + result.body)
        print("----------------------")

    elif args.command == "pr":
        print("--- PR Title ---")
        print(result.title)
        print("\n--- PR Body ---")
        print(result.body)
        print("\n----------------------")

    if result.warnings:
        print("--- 경고 ---")
        for w in result.warnings:
            print(f"[WARNING] {w}")
    if result.errors:
        print("--- 에러 ---")
        for e in result.errors:
            print(f"[ERROR] {e}")

    return 0



if __name__ == "__main__":
    raise SystemExit(main())