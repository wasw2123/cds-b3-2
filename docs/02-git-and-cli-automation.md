# 02. Git 명령어 연동 & Python CLI 개발 기초

> **이 문서를 읽고 나면 설명할 수 있어야 할 것**
> - `git status`, `git diff` 같은 Git 명령 실행 결과를 Python 프로그램 입력으로 연결하는 방식과 자동화 흐름
> - 사용자 친화적이고 확장 가능한 CLI(Command-Line Interface) 도구를 설계하는 기본 원칙

---

## 1. Python에서 외부 명령어 실행하기 (`subprocess`)

터미널에서 사람이 직접 치는 `git status`, `git diff` 같은 명령을 Python 코드 안에서 실행하고 그 출력 텍스트를 가져오려면 표준 라이브러리인 **`subprocess.run()`**을 사용합니다.

```python
import subprocess

result = subprocess.run(
    ["git", "status", "--short"],
    capture_output=True,  # stdout, stderr를 파이프로 잡아 문자열로 받음
    text=True,            # bytes 대신 str로 디코딩
    encoding="utf-8",     # OS별 기본 인코딩 차이 방지 (Windows cp949 문제 예방)
    errors="replace",     # 깨진 바이트가 섞여도 UnicodeDecodeError로 죽지 않게 처리
    check=False,          # True면 종료 코드가 0이 아닐 때 CalledProcessError 발생
)

if result.returncode != 0:
    print("Git 명령 실패:", result.stderr)
else:
    print(result.stdout)
```

### 초보자가 꼭 알아야 할 `subprocess` 핵심 포인트 4가지
1. **`shell=True` 대신 리스트(`["git", "status"]`)로 넘겨라**
   - `subprocess.run("git status", shell=True)`처럼 문자열 + `shell=True`를 쓰면, 파일명이나 사용자 입력에 `; rm -rf ...` 같은 특수문자가 섞였을 때 **Command Injection(명령어 주입)** 보안 취약점이 생깁니다.
   - 항상 인자를 리스트로 전달하는 습관을 들이세요.
2. **종료 코드(`returncode` / Exit Code)**
   - 유닉스/리눅스/macOS에서 모든 명령어는 끝날 때 정수 코드를 반환합니다.
   - **`0` = 성공**, **`0이 아닌 값(1, 128 등)` = 실패**입니다.
   - 예: Git 저장소가 아닌 폴더에서 `git status`를 실행하면 `returncode == 128`이 나옵니다.
3. **표준 출력(`stdout`) vs 표준 에러(`stderr`)**
   - 정상 데이터는 `stdout`, 에러·경고·진행 로그는 `stderr`로 나옵니다.
   - `git` 명령이 실패했을 때 원인은 `result.stderr`에 들어있습니다.
4. **Git이 설치되어 있지 않은 환경**
   - `git` 실행 파일 자체를 못 찾으면 `FileNotFoundError`가 발생합니다. 이 예외도 잡아주면 훨씬 친절한 도구가 됩니다.

---

## 2. Git 변경 사항 수집의 디테일 (가장 많이 겪는 함정들!)

단순히 `git diff`만 호출하면 초보자가 꼭 한 번씩 겪는 함정이 있습니다. Git의 3가지 영역(**Working Directory**, **Staging Area(Index)**, **HEAD(마지막 커밋)**)을 떠올리며 아래 차이를 꼭 이해하세요.

```mermaid
flowchart LR
    WD["Working Directory<br/>(작업 중인 파일)"] -- "git add" --> ST["Staging Area<br/>(커밋 예정)"]
    ST -- "git commit" --> HD["HEAD<br/>(마지막 커밋)"]
```

### 함정 1: `git diff`는 `git add`한 변경사항을 보여주지 않는다!
- **`git diff`**: Working Directory vs Staging Area 차이 (아직 `git add` 안 한 수정분)
- **`git diff --staged` (또는 `--cached`)**: Staging Area vs HEAD 차이 (`git add` 해둔 수정분)
- **`git diff HEAD`**: Working Directory vs HEAD 전체 차이 (staged + unstaged 모두 포함!)

> **설계 고민 포인트**:
> - `commit` 명령을 칠 때, 사용자가 이미 `git add`를 해둔 상태라면 `git diff`만 실행했을 때 빈 문자열이 나옵니다!
> - 해결 전략 예시:
>   - `--staged` 옵션 제공, 또는 기본적으로 staged 변경이 있으면 staged를 우선 사용하고 없으면 unstaged를 수집(혹은 둘 다 합쳐서 보여주기)하는 정책을 명확히 정하고 README에 적어두세요.

### 함정 2: 새로 만든 파일(Untracked File)은 `git diff`에 나오지 않는다!
- 파일을 새로 만들고 아직 `git add`를 한 번도 안 했다면, Git이 아직 추적(track)하지 않기 때문에 `git diff`에도 `git diff HEAD`에도 **내용이 전혀 나오지 않습니다**.
- 반면 **`git status --short`**에는 `?? new_file.py` 형태로 잡힙니다.
- 따라서 `git status`에는 파일이 있는데 `git diff`가 비어 있는 경우를 어떻게 다룰지 생각해야 합니다.
  - 예: "변경된 파일 중 추적되지 않은 새 파일(untracked)이 있습니다. `git add` 후 다시 실행해 주세요." 안내 또는 파일명 목록을 컨텍스트에 포함.

### 함정 3: `pr` 명령은 현재 브랜치의 누적 변경사항을 봐야 할 수도 있다
- 보통 커밋을 몇 번 하고 나서 PR을 올립니다. 커밋을 완료한 직후에는 Working Directory가 깨끗해서 `git diff`가 비어 있을 수 있습니다!
- 미션 제약사항은 `git status`, `git diff` 범위로 수집하도록 되어 있으므로:
  - 기본 동작은 `git status` / `git diff`를 수집하되,
  - 만약 `pr` 명령에 `--base main` 같은 옵션(`git diff main...HEAD`)을 선택적으로 지원하면 실무(및 보너스 과제 1: 실제 PR 작성)에서 훨씬 유용해집니다. (단, 기본 실행은 미션 요구사항대로 동작하도록 유지!)

### 자주 쓰는 Git 유틸 명령어 정리
| 목적 | 명령어 | 비고 |
| :--- | :--- | :--- |
| Git 저장소 여부 확인 | `git rev-parse --is-inside-work-tree` | 루트/하위 폴더 여부 확인 (`true` 출력) |
| Git 루트 경로 확인 | `git rev-parse --show-toplevel` | 프로젝트 루트 디렉토리 확인 |
| 변경 파일 목록 (파싱용) | `git status --short` (또는 `--porcelain`) | 사람용 메시지 없이 `M file.py`, `?? new.py` 형태로 깔끔하게 출력 |
| 현재 브랜치 이름 | `git branch --show-current` | PR 생성 시 컨텍스트로 활용 |
| 변경 통계 요약 | `git diff --stat` | 파일별 추가/삭제 줄 수를 한눈에 파악 |

---

## 3. 좋은 Python CLI 프로그램 설계하기

미션은 웹 화면 없이 터미널에서 실행하는 CLI 도구입니다.

```bash
python main.py commit --model gpt-5-mini --temperature 0.2 --max-tokens 300 --safe-mode
python main.py pr --temperature 0.3 --max-tokens 800
```

### Python CLI 파서 선택
- **`argparse` (표준 라이브러리, 추천)**: 별도 설치가 필요 없고 Python 기본 문법만으로 서브커맨드(`commit`, `pr`), 기본값, `--help` 도움말 자동 생성까지 깔끔하게 구현할 수 있습니다.
- **`typer` / `click` (외부 라이브러리)**: 타입 힌트 기반으로 코드가 더 짧아지지만, 입문 단계에서는 `argparse`를 한 번 제대로 써보는 것이 기본기를 다지는 데 좋습니다.

### `argparse` 서브커맨드 + 공통 옵션 패턴
`commit`과 `pr` 둘 다 `--model`, `--temperature`, `--max-tokens`, `--safe-mode`를 받아야 합니다.
초보자가 흔히 하는 실수는 `parent parser`를 쓰지 않아서 `python main.py --model X commit`만 되고 `python main.py commit --model X`가 안 되는 경우입니다.

```python
import argparse

def build_parser() -> argparse.ArgumentParser:
    # 공통 옵션을 별도 파서로 분리 (add_help=False 필수!)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--model", default="gpt-5.4-mini", help="사용할 AI 모델")
    common.add_argument("--temperature", type=float, default=0.2, help="생성 무작위성 (0.0~2.0)")
    common.add_argument("--max-tokens", type=int, default=600, help="최대 출력 토큰 수")
    common.add_argument("--safe-mode", action="store_true", help="민감정보 마스킹 및 diff 제한")

    parser = argparse.ArgumentParser(description="AI 기반 Git 커밋/PR 초안 생성기")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 각 서브커맨드에 parents=[common] 전달 → commit/pr 뒤에서 옵션 사용 가능!
    subparsers.add_parser("commit", parents=[common], help="커밋 메시지 생성")
    subparsers.add_parser("pr", parents=[common], help="PR 제목/본문 초안 생성")

    return parser
```

### CLI 사용자 경험(UX) 기본기
1. **명확한 종료 코드(`sys.exit`)**:
   - 정상 완료 또는 변경 사항 없음: `sys.exit(0)`
   - API Key 누락, Git 저장소 아님, API 호출 실패: `sys.exit(1)`
   - 종료 코드를 정확히 돌려주면 나중에 다른 셸 스크립트나 CI와 연결할 수 있습니다.
2. **로그 레벨/접두사 통일**:
   - `[INFO]`, `[WARN]`, `[ERROR]`, `[DONE]`처럼 상태 접두사를 통일하고, 에러는 `print(..., file=sys.stderr)`로 출력하는 습관이 좋습니다.
3. **`--help`를 문서처럼 쓰기**:
   - 사용자가 `python main.py --help` 또는 `python main.py commit --help`만 쳐도 모든 옵션과 기본값을 알 수 있게 `help="..."` 설명을 충실히 적으세요.

---

## 4. 환경변수 다루기

```python
import os

api_key = os.environ.get("AI_API_KEY")
if not api_key:
    print("[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.", file=sys.stderr)
    print('예) export AI_API_KEY="YOUR_KEY"', file=sys.stderr)
    raise SystemExit(1)
```

- **환경변수 이름 통일**: README에 안내한 변수명(예: `AI_API_KEY` 또는 `GEMINI_API_KEY` / `OPENAI_API_KEY`)과 코드가 읽는 이름이 정확히 일치해야 합니다.
- **`.env` 파일을 지원하고 싶다면**: `python-dotenv`의 `load_dotenv()`를 진입점에서 호출하면 편리합니다. 단, 이미 셸에 설정된 `export AI_API_KEY=...`가 `.env`보다 우선 적용되도록(`override=False`, 기본값) 두는 것이 표준 관례입니다.
