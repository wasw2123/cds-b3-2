# 06. 스스로 완성하는 단계별 구현 가이드 (Hands-on Blueprint)

> 이 문서는 정답 코드를 대신 짜주는 문서가 아닙니다.
> **어떤 파일을 만들고 → 어떤 함수(입력/출력)를 정의하고 → 안에 어떤 로직을 채워 넣은 뒤 → 어떻게 테스트할지**를 안내하는 **설계도(Blueprint)**입니다.
> 각 Step을 직접 작성한 뒤 **Self-Check**를 통과하면 다음 Step으로 넘어가세요!

---

## 전체 프로젝트 목표 구조

```text
cds-b3-2/
├── main.py                  # [Step 6] CLI 진입점 (argparse + 전체 흐름 연결)
├── src/
│   ├── __init__.py
│   ├── git_client.py        # [Step 1] git status / git diff / branch 수집
│   ├── sanitizer.py         # [Step 2] --safe-mode 마스킹 및 파일/줄 수 제한
│   ├── ai_client.py         # [Step 3] 교육장 OpenAI 호환 API(httpx) 호출 & 예외 처리
│   ├── prompts.py           # [Step 4] commit / pr 프롬프트 및 컨벤션 조립
│   └── validator.py         # [Step 5] 길이(72/80자) 및 PR 필수 섹션/불릿 검증·후처리
├── tests/                   # 각 Step마다 직접 작성하는 단위 테스트
│   ├── test_git_client.py
│   ├── test_sanitizer.py
│   ├── test_ai_client.py
│   └── test_validator.py
├── .ai-gitgen.yml           # [보너스 2] 팀 컨벤션 설정 파일 (선택)
├── .env.example             # 환경변수 예시 파일
├── pyproject.toml
└── README.md                # [Step 7] 사용 가이드 문서
```

---

## Step 0. 개발 환경 세팅 & 게이트웨이 스펙 1회 확인

### 1) 해야 할 일
1. 필요한 패키지 설치하기:
   ```bash
   uv add httpx pyyaml python-dotenv
   uv add --dev pytest
   ```
2. 폴더 뼈대 만들기:
   ```bash
   mkdir -p src tests
   touch src/__init__.py
   ```
3. `.env.example` 파일 만들기 (실제 키는 넣지 말고 변수명만!):
   ```dotenv
   AI_API_KEY="your-codyssey-virtual-key"
   AI_API_BASE_URL="https://copa.codyssey.kr/v1"
   ```
4. **게이트웨이 파라미터 동작 1회 확인**:
   - 터미널에 `export AI_API_KEY="발급받은키"` 설정 후, `gpt-5-mini`에 `temperature=0.2`, `max_tokens=100`을 보냈을 때 `200 OK`가 오는지(혹시 `max_completion_tokens`를 요구하거나 `temperature` 제한이 있는지) 짧은 1회 요청으로 확인합니다.

### Self-Check
- [ ] `uv run pytest` 실행 시 에러 없이 실행되는가? (아직 테스트가 없으므로 `collected 0 items`가 나오면 정상)
- [ ] `gpt-5-mini` 모델이 어떤 파라미터(`max_tokens` vs `max_completion_tokens`, `temperature`)를 받는지 확인했는가?

---

## Step 1. Git 변경 사항 수집기 (`src/git_client.py`)

- **권장 브랜치**: `git checkout -b feat/git-client`
- **목표**: 현재 폴더가 Git 저장소인지 확인하고, `git status`, `git diff`, 현재 브랜치명을 안전하게 가져옵니다.

### 1) 직접 작성할 데이터 구조 & 함수 뼈대

```python
# src/git_client.py
from dataclasses import dataclass
import subprocess


class GitError(Exception):
    """Git 저장소가 아니거나 Git 명령 실행에 실패했을 때 발생시키는 커스텀 예외"""


@dataclass
class GitContext:
    branch: str
    status_text: str          # git status --short 원본 출력
    changed_files: list[str]  # 변경된 파일 경로 목록
    diff_text: str            # 수집된 git diff 텍스트
    diff_line_count: int      # diff 줄 수

    @property
    def has_changes(self) -> bool:
        """변경 사항이 존재하는지 여부 반환"""
        # TODO: status_text나 diff_text가 비어 있지 않은지 판단
        ...


def run_git_command(args: list[str]) -> str:
    """
    subprocess.run으로 ["git", *args]를 실행하고 stdout 문자열을 반환합니다.
    실패(returncode != 0)하거나 git이 없으면 GitError를 발생시킵니다.
    """
    # TODO:
    # 1. subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    # 2. FileNotFoundError 처리 -> GitError("Git이 설치되어 있지 않습니다.")
    # 3. returncode != 0 처리 -> GitError(result.stderr.strip() 또는 안내 메시지)
    # 4. 정상 시 result.stdout 반환
    ...


def collect_git_context(staged_only: bool = False, base_branch: str | None = None) -> GitContext:
    """
    현재 저장소의 브랜치, status, diff를 수집해 GitContext로 반환합니다.
    """
    # TODO:
    # 1. git rev-parse --is-inside-work-tree 로 Git 저장소인지 먼저 확인
    # 2. git branch --show-current 로 브랜치 이름 획득 (비어 있으면 "HEAD")
    # 3. git status --short 로 상태 텍스트 및 변경 파일 목록 파싱
    # 4. diff 수집 전략:
    #    - base_branch가 지정되면: git diff f"{base_branch}...HEAD" (보너스 과제용)
    #    - staged_only가 True면: git diff --staged
    #    - 기본: git diff --staged 와 git diff 를 확인해 변경분 수집 (또는 git diff HEAD)
    # 5. GitContext 객체 생성 후 반환
    ...
```

### 2) 고민해 볼 포인트
- `git status --short`의 각 줄은 `" M main.py"`, `"?? new.py"` 형태입니다. 파일명만 깔끔하게 리스트로 뽑으려면 문자열을 어떻게 자르면 될까요?
- 새 파일(`??`)만 있고 아직 `git add`를 안 해서 `diff_text`는 비어 있는데 `status_text`는 있는 경우, 어떻게 안내하거나 처리할까요?

### 3) Self-Check (`tests/test_git_client.py`)
- [ ] 프로젝트 루트에서 `collect_git_context()`를 호출했을 때 현재 수정된 파일 수와 diff 줄 수가 정확히 나오는가?
- [ ] 변경 사항이 하나도 없을 때 `context.has_changes`가 `False`가 되는가?
- [ ] Git 저장소가 아닌 폴더(예: `/tmp`)에서 실행하면 `GitError`가 깔끔하게 발생하는가?

---

## Step 2. Safe Mode & 민감정보 마스킹 (`src/sanitizer.py`)

- **권장 브랜치**: `git checkout -b feat/sanitizer`
- **목표**: AI에게 diff를 보내기 전, 민감정보(API Key, 토큰, 이메일 등)를 마스킹하고 파일 수·줄 수를 제한합니다.

### 1) 직접 작성할 데이터 구조 & 함수 뼈대

```python
# src/sanitizer.py
from dataclasses import dataclass
import re


@dataclass
class SafeModePolicy:
    enabled: bool = False
    max_files: int = 10
    max_lines: int = 200
    mask_secrets: bool = True


@dataclass
class SanitizeResult:
    sanitized_diff: str
    masked_count: int         # 마스킹된 민감정보 건수
    truncated_files: bool     # 파일 수 초과로 잘렸는지 여부
    truncated_lines: bool     # 줄 수 초과로 잘렸는지 여부
    original_line_count: int
    final_line_count: int


def mask_sensitive_data(text: str) -> tuple[str, int]:
    """
    정규표현식 패턴들을 순회하며 민감정보를 [REDACTED_...]로 치환하고,
    (치환된 텍스트, 총 치환 건수)를 반환합니다.
    """
    # TODO:
    # 힌트: re.subn(pattern, replacement, text) 함수를 쓰면
    # (치환된_문자열, 치환된_횟수)를 한 번에 돌려줍니다!
    ...


def limit_diff_size(diff_text: str, max_files: int = 10, max_lines: int = 200) -> tuple[str, bool, bool]:
    """
    diff 텍스트를 파일 개수(max_files)와 줄 수(max_lines) 기준으로 제한합니다.
    반환값: (제한된_diff, 파일_잘림_여부, 줄_잘림_여부)
    """
    # TODO:
    # 힌트 1: git diff에서 각 파일의 시작은 보통 "diff --git "으로 시작합니다.
    # 힌트 2: 줄 단위 제한은splitlines()로 나눈 뒤 [:max_lines]로 자르고
    #         맨 끝에 "... (safe-mode: 이하 N줄 생략됨)"을 붙여주면 좋습니다.
    ...


def apply_safe_mode(diff_text: str, policy: SafeModePolicy) -> SanitizeResult:
    """policy.enabled가 True일 때 마스킹과 크기 제한을 순서대로 적용합니다."""
    ...
```

### 2) Self-Check (`tests/test_sanitizer.py`)
- [ ] 가짜 API 키(`sk-proj-...`), Bearer 토큰, 이메일(`test@example.com`), `PASSWORD="1234"`가 들어간 문자열을 넣었을 때 모두 `[REDACTED...]`로 바뀌고 `masked_count`가 올라가는가?
- [ ] 300줄짜리 가짜 diff를 넣고 `max_lines=200`으로 실행했을 때 200줄까지만 남고 `truncated_lines == True`가 되는가?
- [ ] `policy.enabled == False`일 때는 원본 diff가 그대로 나오는가?

---

## Step 3. AI API 클라이언트 (`src/ai_client.py`)

- **권장 브랜치**: `git checkout -b feat/ai-client`
- **목표**: 환경변수에서 API Key를 읽고, 교육장 게이트웨이(`https://copa.codyssey.kr/v1/chat/completions`)에 `httpx`로 요청을 보내며, 실패 시 명확한 한글 에러 메시지를 제공합니다.

### 1) 직접 작성할 데이터 구조 & 함수 뼈대

```python
# src/ai_client.py
from dataclasses import dataclass
import os
import httpx

DEFAULT_BASE_URL = "https://copa.codyssey.kr/v1"
DEFAULT_MODEL = "gpt-5.4-mini"  # temperature, max_tokens 모두 지원하는 0.5배수 모델


class AIClientError(Exception):
    """API 키 누락, 네트워크 오류, HTTP 상태 코드 오류 시 발생시키는 커스텀 예외"""


@dataclass
class AIRequestConfig:
    model: str = DEFAULT_MODEL
    temperature: float = 0.2
    max_tokens: int = 600
    timeout: float = 30.0


@dataclass
class AIResponse:
    content: str
    model: str
    finish_reason: str | None
    prompt_tokens: int
    completion_tokens: int
    call_count: int = 1


def get_api_key() -> str:
    """
    AI_API_KEY 환경변수를 읽어 반환합니다.
    없거나 빈 문자열이면 AIClientError를 발생시킵니다.
    """
    ...


def generate_completion(
    system_prompt: str,
    user_prompt: str,
    config: AIRequestConfig,
    client: httpx.Client | None = None,
) -> AIResponse:
    """
    OpenAI 호환 /chat/completions 엔드포인트를 1회 호출해 AIResponse를 반환합니다.
    """
    # TODO:
    # 1. get_api_key() 및 base_url(환경변수 AI_API_BASE_URL 또는 DEFAULT_BASE_URL) 확인
    # 2. headers와 payload(model, messages, temperature, max_tokens) 구성
    # 3. client가 주입되었으면 client.post(...), 아니면 httpx.post(...) 호출
    # 4. 예외 처리:
    #    - httpx.TimeoutException -> AIClientError("응답 시간 초과...")
    #    - httpx.RequestError -> AIClientError("네트워크 연결 실패...")
    #    - status_code별 분기 (400, 401, 403, 404, 413, 429, 500+) -> 원인을 담은 AIClientError
    # 5. 응답 JSON에서 choices[0].message.content, finish_reason, usage 파싱 후 반환
    ...
```

### 2) Self-Check (`tests/test_ai_client.py`)
- [ ] `AI_API_KEY` 환경변수가 없을 때 `"AI_API_KEY 환경변수가 설정되지 않았습니다"` 에러가 발생하는가?
- [ ] `httpx.MockTransport`로 가짜 `200 OK`, `401 Unauthorized`, `429 Too Many Requests` 응답을 주입했을 때 각각 의도한 `AIResponse`와 `AIClientError`가 나오는가?

---

## Step 4. 프롬프트 설계기 (`src/prompts.py`)

- **권장 브랜치**: `git checkout -b feat/prompts`
- **목표**: `GitContext`와 (선택적인) 팀 컨벤션 설정을 받아 `commit`용과 `pr`용 `(system_prompt, user_prompt)` 쌍을 생성합니다.

### 1) 직접 작성할 함수 뼈대

```python
# src/prompts.py
from dataclasses import dataclass, field
from src.git_client import GitContext


@dataclass
class ConventionConfig:
    """보너스 과제 2(컨벤션 커스터마이징)까지 고려한 설정 객체"""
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
    반환값: (system_prompt, user_prompt)
    - 커밋 제목 1줄 필수 (50자 이내 권장, 최대 72자, type: 제목 형식)
    - 본문에는 변경 파일 1~3개 언급 또는 핵심 변경 사항 1~2개 불릿(`- `) 요약 포함
    - 불필요한 인사말이나 코드블록(```) 없이 순수 커밋 메시지만 출력하도록 지시
    """
    ...


def build_pr_prompts(
    git_ctx: GitContext,
    sanitized_diff: str,
    convention: ConventionConfig | None = None,
) -> tuple[str, str]:
    """
    반환값: (system_prompt, user_prompt)
    - 첫 줄(또는 구분된 영역)에 PR 제목 1줄 (최대 80자)
    - 본문에 반드시 ## Why, ## What, ## How to Test 섹션 헤더 포함
    - 각 섹션마다 최소 1개 이상의 불릿(`- `) 포함
    """
    ...
```

### 2) 고민해 볼 포인트
- PR 출력에서 **"PR 제목"**과 **"PR 본문"**을 코드로 깔끔하게 분리하려면 프롬프트에서 어떤 출력 형식을 요구하는 게 가장 안전할까요?
  - 방법 A: 첫 줄은 `TITLE: <제목>`으로 시작하고, 그 아래에 `## Why` 본문을 쓰게 하기
  - 방법 B: JSON(`{"title": "...", "why": [...], "what": [...], "how_to_test": [...]}`)으로 응답하게 한 뒤 Python이 마크다운으로 조립하기

---

## Step 5. 출력 형식 검증 및 다듬기 (`src/validator.py`)

- **권장 브랜치**: `git checkout -b feat/validator`
- **목표**: AI 응답 텍스트에서 불필요한 코드펜스(` ``` `)를 벗겨내고, 길이 제한(커밋 제목 72자, PR 제목 80자)과 필수 구성요소(PR 3대 섹션 + 불릿)를 검증·보정합니다.

### 1) 직접 작성할 데이터 구조 & 함수 뼈대

```python
# src/validator.py
from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    is_valid: bool
    title: str
    body: str
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def strip_code_fences(text: str) -> str:
    """AI가 습관적으로 감싸는 ```markdown ... ``` 코드블록을 제거합니다."""
    ...


def validate_and_format_commit(raw_text: str) -> ValidationResult:
    """
    1. 코드펜스 및 앞뒤 공백 정리
    2. 첫 줄(제목)과 나머지(본문) 분리
    3. 제목 길이 체크:
       - 50자 초과 ~ 72자 이하: warnings에 권장 길이 초과 알림 추가
       - 72자 초과: 후처리(자연스럽게 자르기) 또는 is_valid=False로 표기
    4. 본문이 있을 경우 불릿(`- `) 또는 변경 파일 언급이 있는지 확인
    """
    ...


def validate_and_format_pr(raw_text: str) -> ValidationResult:
    """
    1. PR 제목(1줄, 최대 80자)과 PR 본문 분리
    2. 본문에 'Why', 'What', 'How to Test' 섹션 헤더가 모두 존재하는지 검사
    3. 각 섹션 아래에 최소 1개 이상의 불릿(`- ` 또는 `* `)이 있는지 검사
    4. 누락 시 errors에 구체적인 실패 사유 기록 (재생성 프롬프트 피드백이나 후처리에 활용)
    """
    ...
```

### 2) Self-Check (`tests/test_validator.py`)
- [ ] 85자짜리 커밋 제목을 넣었을 때 72자 규칙 위반을 정확히 감지(또는 후처리)하는가?
- [ ] `## How to Test` 섹션이 빠졌거나 불릿이 하나도 없는 PR 본문을 넣었을 때 `is_valid == False`와 구체적인 에러 이유를 반환하는가?

---

## Step 6. CLI 진입점 및 전체 흐름 조립 (`main.py`)

- **권장 브랜치**: `git checkout -b feat/cli`
- **목표**: Step 1 ~ 5에서 만든 모듈들을 하나로 묶어 `python main.py commit`과 `python main.py pr`이 끝까지 동작하게 만듭니다.

### 1) `main.py`의 실행 흐름 순서 (의사코드)
```python
# 1. argparse로 명령(commit / pr)과 옵션(--model, --temperature, --max-tokens, --safe-mode 등) 파싱
# 2. GitContext 수집 (Step 1)
#    - GitError 발생 시 -> [ERROR] 출력 후 sys.exit(1)
#    - 변경 사항 없을 시 -> "[INFO] 변경 사항이 없습니다..." 출력 후 sys.exit(0)
# 3. 수집 완료 로그 출력:
#    - "[INFO] Git status 수집 완료: N개 파일 변경 감지"
#    - "[INFO] Git diff 수집 완료: M줄"
# 4. --safe-mode 켜져 있으면 apply_safe_mode 실행 (Step 2) 및 마스킹/생략 로그 출력
# 5. 명령(commit vs pr)에 맞는 프롬프트 조립 (Step 4)
# 6. "[INFO] AI API 요청 중..." 출력 후 generate_completion 호출 (Step 3)
#    - AIClientError 발생 시 -> [ERROR] 출력 후 sys.exit(1)
# 7. 응답 검증 및 후처리 (Step 5)
#    - (재생성 전략을 택했다면) is_valid가 False일 때 errors를 피드백으로 넣어 최대 1회만 재호출 (총 호출 <= 2회 보장!)
# 8. "[DONE] ... 생성 완료 (API 호출 횟수: K회)" 및 구분선(--- Commit Message --- 등)과 함께 최종 출력!
```

### 2) Self-Check (통합 테스트)
- [ ] `AI_API_KEY`를 잠시 해제(`unset AI_API_KEY`)하고 `uv run python main.py commit` 실행 시 친절한 에러 메시지가 나오는가?
- [ ] 변경 사항이 없을 때 실행하면 API를 호출하지 않고(0회) 바로 종료하는가?
- [ ] 파일을 조금 수정한 뒤 `commit`, `pr`, `--safe-mode`, `--temperature 0.3` 등을 각각 실행했을 때 요구사항 양식대로 출력되는가?

---

## Step 7. `README.md` 작성, GitHub Push & 보너스 과제

1. `docs/00-mission.md`의 **기능 요구사항 체크리스트(A~G)**를 위에서부터 하나씩 체크하며 빠진 항목이 없는지 점검합니다.
2. `README.md`에 설치 방법, 환경변수 설정(`AI_API_KEY`), 실행 예시, 실제 출력 결과 예시, 보안(`--safe-mode`) 및 비용/호출 횟수 제한 안내를 작성합니다.
3. GitHub 리포지토리를 생성하고 커밋 히스토리와 브랜치 흐름이 보이도록 push합니다.
4. 이어서 보너스 과제 1(실제 이전 미션 저장소에 PR 1건 생성), 보너스 과제 2(컨벤션 설정 파일), 보너스 과제 3(safe-mode 숫자 기준 옵션 및 ON/OFF 비교)을 차례대로 정복합니다!
