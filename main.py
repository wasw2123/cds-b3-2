
import argparse


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)

    common.add_argument("--model", default="gpt-5.4-mini", help="사용할 AI Model")
    common.add_argument("--temperature", type=float, default=0.2, help="생성 무작위성")
    common.add_argument("--max-tokens", type=int, default=600, help="최대 출력 토큰 수")
    common.add_argument("--safe-mode", action=argparse.BooleanOptionalAction, default=True, help="민감정보 마스킹 및 diff 크기 제한(기본값 켜짐 / 끄려면 --no-safe-mode)")
    common.add_argument("--max-files", type=int, default=10, help="최대 변경 파일 수")
    common.add_argument("--max-lines", type=int, default=200, help="최대 변경 라인 수")

    parser = argparse.ArgumentParser(description="AI기반 Git 자동 커밋, PR 생성기")

    subparsers = parser.add_subparsers(dest="command", required=True)
    commit_parser = subparsers.add_parser("commit", parents=[common], help="Commit message gen")
    commit_parser.add_argument("--staged", action="store_true", help="staged 변경 사항만 대상")

    pr_parser = subparsers.add_parser("pr", parents=[common], help="PR message gen")
    pr_parser.add_argument("--base", default=None, help="비교할 기준 브런치 (예: main)")

    return parser