# AI 기반 Git 커밋 메시지 / PR 초안 자동 생성기 (`cds-b3-2`)

로컬 Git 저장소의 변경 사항(`git status`, `git diff`)을 수집하여 AI API(OpenAI 호환 게이트웨이)로 전달하고, 실무 규칙에 맞는 **커밋 메시지**와 **Pull Request 제목/본문 초안**을 터미널에 자동 생성해 주는 Python CLI 도구입니다.

---

## 주요 기능

- **Git 변경 사항 자동 수집** (`src/git_client.py`)
  - 현재 브랜치, `git status --short`(변경 파일 목록), `git diff`(staged / unstaged / 기준 브랜치 비교)를 수집합니다.
  - 변경 사항이 없거나 Git 저장소가 아닌 경우 안내 메시지를 출력하고 안전하게 종료합니다.
- **Safe Mode 기본 활성화 (보안 및 전송량 제한)** (`src/sanitizer.py`)
  - 외부 AI 서버로 코드가 전송되기 전에 **파일 수(기본 10개)** 및 **줄 수(기본 200줄)**를 먼저 제한하고, 살아남은 텍스트에서 6종의 민감정보 패턴을 정규표현식으로 마스킹합니다.
  - 보안을 위해 기본적으로 켜져 있으며(`--safe-mode`), 끌 때만 `--no-safe-mode`를 사용합니다.
- **OpenAI 호환 REST API 직접 연동 (`httpx`)** (`src/ai_client.py`)
  - 환경변수 `AI_API_KEY`로 인증하며, `model`, `temperature`, `max_tokens`, `timeout` 파라미터를 CLI 옵션으로 제어합니다.
  - 키 누락, 타임아웃, 네트워크 연결 실패, HTTP 상태 코드 오류 시 원인을 포함한 에러 메시지를 출력합니다.
- **프롬프트 설계 및 출력 형식 검증/재요청** (`src/prompts.py`, `src/validator.py`)
  - 커밋 제목 길이(50자 권장, 최대 72자), 변경 파일 언급 여부, 불릿(`- `) 형식을 검증합니다.
  - PR 제목 길이(최대 80자), 필수 섹션(`## Why`, `## What`, `## How to Test`) 및 각 섹션별 최소 1개 불릿 포함 여부를 검증합니다.
  - 마크다운 코드펜스(` ``` `)를 자동 제거하고, 규칙 위반 시 오류 사유를 반영해 재요청합니다(최대 3회 제한, 정상 시 1회 호출).

---

## 프로젝트 구조

```text
cds-b3-2/
├── main.py              # CLI 진입점 (argparse 파싱, 전체 실행 흐름 오케스트레이션)
├── src/
│   ├── __init__.py
│   ├── git_client.py    # git status / git diff / branch 수집 및 GitError 처리
│   ├── sanitizer.py     # Safe Mode (diff 크기 제한 및 정규식 민감정보 마스킹)
│   ├── ai_client.py     # httpx 기반 OpenAI 호환 REST API 호출 및 예외 처리
│   ├── prompts.py       # commit / pr 시스템·유저 프롬프트 조립 (ConventionConfig)
│   └── validator.py     # 코드펜스 제거, 길이·섹션·불릿·파일명 검증 및 후처리
├── docs/                # 미션 명세서 및 학습·설계 문서
├── .ai-gitgen.yml       # 팀 커밋/PR 컨벤션 설정 파일 (YAML)
├── .env.example         # 환경변수 설정 템플릿
├── pyproject.toml       # 프로젝트 메타데이터 및 의존성 정의
└── README.md            # 사용 가이드 문서
```

---

## 사전 요구사항 및 설치 방법

- **Python**: 3.10 이상 (개발 환경: Python 3.13)
- **Git**: 로컬에 `git` CLI 설치 및 초기화된 Git 저장소
- **패키지 매니저**: [`uv`](https://docs.astral.sh/uv/) (또는 `pip`)

### 1. 저장소 클론 및 의존성 설치

```bash
git clone <REPOSITORY_URL>
cd cds-b3-2

# uv를 사용하는 경우 (권장)
uv sync
```

*(직접 가상환경과 `pip`을 사용하는 경우 `httpx`, `python-dotenv`, `pyyaml` 패키지를 설치하세요.)*

---

## 환경변수(API Key) 설정 방법

API Key는 보안을 위해 코드에 하드코딩하지 않고 **환경변수**로만 관리합니다.

### 방법 1: 터미널에서 직접 설정 (macOS / Linux)

```bash
export AI_API_KEY="YOUR_API_KEY"

# (선택) 다른 OpenAI 호환 엔드포인트를 사용할 경우에만 지정
# 기본값: https://copa.codyssey.kr/v1
export AI_API_BASE_URL="https://copa.codyssey.kr/v1"
```

### 방법 2: `.env` 파일 사용 (로컬 개발용)

`.env.example`을 복사해 `.env` 파일을 생성하고 키를 입력합니다. (`.env`는 `.gitignore`에 등록되어 Git에 커밋되지 않습니다.)

```bash
cp .env.example .env
```

```dotenv
AI_API_KEY="YOUR_API_KEY"
AI_API_BASE_URL="https://copa.codyssey.kr/v1"
```

---

## 사용 방법 및 CLI 옵션

프로젝트 루트(Git 저장소)에서 아래 명령을 실행합니다.

### 기본 명령어

```bash
# 커밋 메시지 자동 생성
uv run python main.py commit

# staged(git add)된 변경 사항만 대상으로 커밋 메시지 생성
uv run python main.py commit --staged

# Pull Request 제목/본문 초안 생성 (현재 작업 변경 사항 기준)
uv run python main.py pr

# 기준 브랜치(예: main)와 현재 브랜치(HEAD) 비교로 PR 초안 생성
uv run python main.py pr --base main

# 도움말 확인
uv run python main.py --help
uv run python main.py commit --help
uv run python main.py pr --help
```

### 전체 옵션 표

| 옵션 | 적용 명령 | 기본값 | 설명 |
| :--- | :---: | :---: | :--- |
| `--model` | 공통 | `gpt-5.4-mini` | 호출할 AI 모델 ID |
| `--temperature` | 공통 | `0.2` | 생성 무작위성 (낮을수록 일관된 형식 유지) |
| `--max-tokens` | 공통 | `600` | 최대 출력 토큰 수 (너무 작으면 출력 절단·컨텍스트 손실 주의; commit 300~500 / pr 600~1200 권장) |
| `--timeout` | 공통 | `30.0` | HTTP 응답 대기 시간(초) |
| `--safe-mode` / `--no-safe-mode` | 공통 | `True` (켜짐) | 민감정보 마스킹 및 diff 크기 제한 ON/OFF |
| `--max-files` | 공통 | `10` | Safe Mode 시 전송할 최대 파일 수 |
| `--max-lines` | 공통 | `200` | Safe Mode 시 전송할 최대 diff 줄 수 |
| `--config` | 공통 | `./.ai-gitgen.yml` | 팀 컨벤션 YAML 설정 파일 경로 (`--config ""`로 미적용 가능) |
| `--staged` | `commit` | `False` | `git diff --staged` 변경 사항만 수집 |
| `--base` | `pr` | `None` | 비교 기준 브랜치 지정 (`git diff <base>...HEAD`) |

### 옵션 조합 예시

```bash
# 모델·파라미터를 직접 지정해 커밋 메시지 생성
uv run python main.py commit --model gpt-5.4 --temperature 0.3 --max-tokens 400

# Safe Mode 제한 기준을 조정해 PR 초안 생성
uv run python main.py pr --base main --max-files 5 --max-lines 150

# Safe Mode를 끄고 전체 diff 전송
uv run python main.py commit --no-safe-mode
```

---

## 실행 및 출력 예시

### 1. 커밋 메시지 생성 (`uv run python main.py commit`)

```text
[INFO] Git Status 수집 완료. 6개 파일 변경 감지
[INFO] Git diff 수집 완료. 213줄
[INFO] 마스크 처리된 횟수: 0회
[INFO] 최종 적용 라인: 200줄
[INFO] AI API 요청 중...
[DONE] 생성 완료 (AI API 호출 횟수: 1회)

--- Commit Message ---
feat: CLI 실행 흐름과 PR/커밋 생성 지원

- main.py에 main 진입점, timeout 옵션, AI/Git 예외 처리, 검증 재시도 로직을 추가해 커밋/PR 메시지 생성을 실제 실행 가능하게 구성
- src/git_client.py, src/prompts.py, src/ai_client.py에서 PR용 변경 파일 수집 보강 및 프롬프트/문구 정리
----------------------
```

### 2. PR 제목/본문 생성 (`uv run python main.py pr --base main`)

```text
[INFO] 현재 브렌치: feat/cli
[INFO] Git Status 수집 완료. 3개 파일 변경 감지
[INFO] Git diff 수집 완료. 281줄
[INFO] 마스크 처리된 횟수: 0회
[INFO] 최종 적용 라인: 200줄
[INFO] AI API 요청 중...
[DONE] 생성 완료 (AI API 호출 횟수: 1회)

--- PR Title ---
feat: CLI 서브커맨드와 PR 프롬프트/검증 로직 추가

--- PR Body ---
## Why
- 커밋 메시지 생성과 PR 메시지 생성을 하나의 CLI에서 분리해 사용할 수 있도록 하기 위해
- AI 출력 형식을 실무 규칙에 맞게 통제하고, 결과물의 일관성을 높이기 위해
- 코드블록 제거 및 길이 검증으로 생성 결과의 품질을 안정화하기 위해

## What
- `commit`, `pr` 서브커맨드를 지원하는 argparse 기반 CLI 파서를 추가함
- 커밋/PR 각각에 맞는 시스템 프롬프트와 사용자 프롬프트 생성 로직을 분리함
- PR 메시지용 출력 형식과 작성 규칙을 정의하는 `ConventionConfig`를 추가함
- AI 응답에서 코드펜스를 제거하고 커밋 결과를 검증하는 `ValidationResult` 및 검증 함수 초안을 추가함

## How to Test
- `python main.py --help`로 최상위 CLI와 서브커맨드가 노출되는지 확인
- `python main.py commit --help`, `python main.py pr --help`로 각 옵션이 정상 표시되는지 확인
- 샘플 diff를 넣어 프롬프트 생성 결과에 `## Why`, `## What`, `## How to Test` 형식이 포함되는지 확인
- AI 응답 예시를 `validate_and_format_commit`에 넣어 코드블록 제거와 제목 길이 검증이 동작하는지 확인

----------------------
```

### 3. 예외 상황 출력 예시

```text
# API Key 미설정 시
[ERROR] ai api key 값이 비어있습니다.

# 변경 사항이 없을 때
[INFO] 변경 사항이 없습니다.

# 네트워크 연결 실패 시
[ERROR] 네트워크 연결에 실패하였습니다.
```

---

## 보안 및 운영 주의사항

### 1. 민감정보 포함 가능성과 Safe Mode 대응
`git diff`에는 테스트 중 임시로 입력한 API 키, 토큰, 이메일 등이 포함될 수 있습니다. 본 도구는 **기본적으로 Safe Mode가 활성화(`--safe-mode`)**되어 아래 3단계 순서로 전송 데이터를 보호합니다.

1. **민감·대용량 파일 블록 제외 (`exclude_files`)**: `.env`, `uv.lock`, `package-lock.json`, `.pem`, `.key`가 포함된 diff 블록 전체를 전송 대상에서 제외하고 제외된 파일 수를 집계합니다.
2. **전송량 제한 (선행 적용)**: 최대 `--max-files`(기본 **10개 파일**), `--max-lines`(기본 **200줄**)로 diff를 축소하여 불필요한 대용량 전송 및 토큰 낭비를 방지합니다.
3. **정규표현식 기반 민감정보 마스킹 (6종)**:
   - 휴대폰 번호 (`010-XXXX-XXXX`) → `[REDACTED_PHONE]`
   - 이메일 주소 → `[REDACTED_EMAIL]`
   - 교육장 API Key (`sk-cody-live-...`) → `[REDACTED_AI_API_KEY]`
   - GitHub Personal Access Token (`ghp_...`) → `[REDACTED_GITHUB_TOKEN]`
   - HTTP `Bearer` 인증 토큰 → `Bearer [REDACTED_TOKEN]`
   - 비밀 변수 할당 (`api_key`, `secret`, `token`, `password`) → `변수명="[REDACTED]"`

> 정규표현식 마스킹은 모든 패턴을 100% 완벽히 탐지하지는 못하므로, 민감한 파일(`.env`, 인증서 등)은 애초에 `.gitignore`로 추적에서 제외하고 생성 결과는 반드시 사용자가 직접 검토한 뒤 적용하세요.

### 2. 비용·요청 횟수 제한 및 권장 사용법
- **기본 모델 선정 (`gpt-5.4-mini`)**: 차감 배수가 `0.5`로 가장 경제적이면서 `temperature`와 `max_tokens` 파라미터를 모두 정상 지원합니다. *(참고: `gpt-5-mini`는 추론 계열 모델 특성상 `temperature`/`max_tokens` 전달 시 게이트웨이에서 `502 provider_error`를 반환하여 `gpt-5.4-mini`를 기본값으로 채택했습니다.)*
- **요청 횟수 제어**: 정상 동작 시 **1회 호출**로 결과를 생성하며, 출력 형식 검증 실패 시에만 오류 피드백을 담아 재요청합니다(최대 3회 상한, 실행 로그에 실제 호출 횟수 표시).
- **권장 사용법**:
  - `git add`로 커밋할 파일만 묶은 뒤 `commit --staged`로 실행하면 입력 토큰을 줄이고 더 정확한 커밋 메시지를 얻을 수 있습니다.
  - 본 도구는 텍스트 초안 출력까지만 담당하며, `git push`나 GitHub PR 자동 생성은 수행하지 않습니다. 출력된 초안을 검토·수정한 뒤 직접 커밋/PR에 반영하세요.

### 3. API 파라미터(`max_tokens`, `temperature`)의 출력 품질 영향 및 절단 주의

#### `max_tokens`로 인한 출력 절단 위험과 컨텍스트 손실
- `max_tokens`는 AI 모델이 응답으로 생성할 수 있는 **최대 출력 토큰 수의 상한**을 지정합니다.
- **값이 너무 작을 때의 위험**: 응답 생성 도중 토큰 한도에 도달하면 서버가 문장을 끝맺지 못한 채 강제로 생성을 종료(`finish_reason == "length"`)합니다. 이 경우 **출력 절단**이 발생하며, 커밋 본문의 핵심 변경 불릿이 끊기거나 PR 본문 후반부 섹션(`## How to Test`, `## Checklist`) 등 **중요 컨텍스트가 손실**됩니다.
- **값이 지나치게 클 때의 영향**: 불필요하게 장황한 설명이 생성될 여지가 커지고, 출력 토큰 증가에 따라 응답 시간과 API 크레딧 소모가 늘어납니다.

#### 컨텍스트 유지 방안 및 사용자 주의사항
| 구분 | 권장 `--max-tokens` | 설명 및 주의사항 |
| :--- | :---: | :--- |
| `commit` 생성 | `300 ~ 500` (기본 `600`) | 제목 1줄 + 본문 불릿 1~3개 생성에 충분. `150` 이하로 줄이면 본문 절단 위험 높음 |
| `pr` 생성 | `600 ~ 1200` (기본 `600`) | `Why`/`What`/`How to Test`/`Checklist` 4개 섹션 포함. 변경 규모가 크면 `--max-tokens 1000` 이상 권장 |

1. **자동 절단 감지 확인**: 본 도구는 API 응답의 `finish_reason == "length"`를 감지해 `[WARNING] 응답이 max_tokens(...) 상한에 도달해 출력이 절단되었습니다` 경고를 출력합니다. 해당 경고가 표시되면 잘린 초안을 그대로 사용하지 말고 **`--max-tokens` 값을 높여 재실행**하세요.
2. **입력 컨텍스트 정리로 출력 품질 유지**: 변경 파일이 많을 때는 `--staged`로 커밋 단위를 쪼개거나 `--safe-mode`(`--max-files`, `--max-lines`)로 불필요한 대용량 파일(`.env`, `uv.lock` 등)을 제외해 핵심 변경 컨텍스트가 유지되도록 사용하세요.
3. **`temperature` 설정 주의**: 기본값 `0.2`처럼 낮은 값을 유지해야 정해진 템플릿과 diff 사실에 충실한 출력이 나오며, `0.7` 이상으로 높이면 문체 변형·형식 이탈·diff에 없는 내용 생성 위험이 커집니다.

---

## 보너스 과제 증빙

### 안전 모드(Safe Mode) 고도화 정책 및 ON/OFF 비교

#### 적용 정책 (숫자 기준 포함)
| 항목 | 기본값 / 정책 | 조정 방법 |
| :--- | :--- | :--- |
| 기본 활성화 여부 | **ON (`True`)** (Secure by Default) | `--safe-mode` / `--no-safe-mode` |
| 최대 전송 파일 수 | **10개 파일** | `--max-files <N>` |
| 최대 전송 diff 줄 수 | **200줄** | `--max-lines <N>` |
| 제외 파일 패턴 (5종) | `.env`, `uv.lock`, `package-lock.json`, `.pem`, `.key` | `SafeModePolicy.exclude_files` |
| 정규표현식 마스킹 규칙 (6종) | 휴대폰, 이메일, `sk-cody-live-*`, `ghp_*`, `Bearer` 토큰, 비밀 변수 할당 | `MASK_PATTERN` |

#### 테스트 1: 민감정보·제외 파일 포함 복합 diff (총 233줄) ON/OFF 비교

`.env`, `uv.lock` 파일 블록과 6종 민감정보가 포함된 233줄짜리 샘플 diff에 `apply_safe_mode()`를 적용한 결과 비교입니다.

| 지표 | Safe Mode OFF (`enabled=False`) | Safe Mode ON (`max_files=10, max_lines=200`) |
| :--- | :---: | :---: |
| 원본 diff 줄 수 | 233줄 | 233줄 |
| 최종 전송 줄 수 | **233줄** (`truncated_lines=False`) | **200줄** (`truncated_lines=True`) |
| 제외된 파일 블록 수 | 0개 (`.env`, `uv.lock` 원본 포함) | **2개** (`.env`, `uv.lock` 블록 전체 제거) |
| 마스킹 처리 건수 | 0건 (민감정보 원문 그대로 노출) | **8건** (6종 패턴 전부 `[REDACTED]` 치환) |

- **Safe Mode OFF 전송 텍스트 일부 (민감정보 및 `.env` 원문 노출)**:
  ```diff
  diff --git a/.env b/.env
  +AI_API_KEY="sk-cody-live-abcdefghijklmnopqrstuvwxyz123456"
  +DB_PASSWORD="super_secret_db_password"
  diff --git a/uv.lock b/uv.lock
  +version = 1
  diff --git a/src/config.py b/src/config.py
  +CONTACT_PHONE = "010-1234-5678"
  ```
- **Safe Mode ON 전송 텍스트 일부 (`.env`/`uv.lock` 제거 + 6종 민감정보 마스킹 + 200줄 제한)**:
  ```diff
  diff --git a/src/config.py b/src/config.py
  +CONTACT_PHONE = "[REDACTED_PHONE]"
  +ADMIN_EMAIL = "[REDACTED_EMAIL]"
  +API_TOKEN="[REDACTED]"
  +GITHUB_TOKEN="[REDACTED]"
  +AUTH_HEADER = "Bearer [REDACTED_TOKEN]"
  +DB_SECRET="[REDACTED]"
  ```

#### 테스트 2: 실제 CLI 실행 (`--safe-mode --max-lines 50` vs `--no-safe-mode`)

동일한 변경 사항(105줄 diff)에서 CLI 옵션으로 Safe Mode ON/OFF를 전환해 실행한 결과입니다.

- **Safe Mode ON (`uv run python main.py commit --safe-mode --max-lines 50`)**:
  ```text
  [INFO] Git Status 수집 완료. 3개 파일 변경 감지
  [INFO] Git diff 수집 완료. 105줄
  [INFO] 마스크 처리된 횟수: 0회
  [INFO] 최종 적용 라인: 50줄
  [INFO] 제외된 파일 수: 0개
  [INFO] AI API 요청 중...
  [DONE] 생성 완료 (AI API 호출 횟수: 1회)
  ```
- **Safe Mode OFF (`uv run python main.py commit --no-safe-mode`)**:
  ```text
  [INFO] Git Status 수집 완료. 3개 파일 변경 감지
  [INFO] Git diff 수집 완료. 105줄
  [INFO] AI API 요청 중...
  [DONE] 생성 완료 (AI API 호출 횟수: 1회)
  ```

---

### 커밋/PR 템플릿 커스터마이징 (팀 컨벤션 및 적용 전/후 비교)

#### 정의한 팀 컨벤션 (`.ai-gitgen.yml`)
프로젝트 루트의 `.ai-gitgen.yml`을 `pyyaml`로 읽어 `ConventionConfig`에 주입하며, `--config` 옵션으로 경로를 지정하거나 `--config ""`로 비활성화할 수 있습니다.

```yaml
commit_types:
  - feat
  - fix
  - docs
  - refactor
  - test
  - chore
use_scope: true
commit_title_max_len: 50
pr_title_max_len: 80
language: ko
extra_rules:
  - "커밋 제목에 변경 모듈명을 스코프로 표기할 것 (예: feat(sanitizer): ...)"
  - "PR 본문은 정중한 해요체로 작성하고, 맨 아래에 '## Checklist' 섹션('- [ ] 로컬 실행 확인')을 포함할 것"
```

| 규칙 항목 | 적용 전 (기본 `ConventionConfig`) | 적용 후 (`.ai-gitgen.yml`) |
| :--- | :--- | :--- |
| 제목 형식 | `<type>: <제목>` | **`<type>(<scope>): <제목>`** (`use_scope: true`) |
| 문체 / 톤 | 기본 간결체 (`~함`, `~추가`) | **정중한 해요체** (`~해요`, `~추가했어요`) |
| PR 추가 섹션 | `Why`, `What`, `How to Test` | 기존 3개 섹션 + **`## Checklist` (`- [ ] 로컬 실행 확인`)** |

#### 커밋 메시지 생성 비교 (동일 diff 97줄 기준)

- **적용 전 (`uv run python main.py commit --config ""`)**:
  ```text
  --- Commit Message ---
  feat: 설정 파일로 커밋/PR 형식 지원

  - main.py에서 `--config` 옵션과 `.ai-gitgen.yml` 로드 로직을 추가해 컨벤션 설정을 읽도록 변경
  - src/prompts.py에서 `use_scope` 여부에 따라 커밋/PR 제목 형식을 `<type>(<scope>)` 또는 `<type>`로 동적으로 생성하도록 수정
  ----------------------
  ```
- **적용 후 (`uv run python main.py commit --config ./.ai-gitgen.yml`)**:
  ```text
  --- Commit Message ---
  feat(prompts): 커밋·PR 제목 스코프 옵션 추가

  - main.py에서 .ai-gitgen.yml 설정을 읽어 ConventionConfig를 로드하고, build_commit_prompts/build_pr_prompts에 전달하도록 변경했어요.
  - src/prompts.py에서 use_scope 값에 따라 `<type>(<scope>)` 또는 `<type>` 형식으로 출력 템플릿을 동적으로 생성하도록 수정했어요.
  - .ai-gitgen.yml 추가로 기본 설정 파일 경로를 지원하도록 했어요.
  ----------------------
  ```

#### PR 제목/본문 생성 비교 (동일 diff 97줄 기준)

- **적용 전 (`uv run python main.py pr --config ""`)**:
  ```text
  --- PR Title ---
  feat: 설정 파일로 커밋/PR 제목 포맷을 유연하게 지정

  --- PR Body ---
  ## Why
  - 팀별 커밋/PR 작성 규칙이 달라 제목 포맷을 설정으로 제어할 필요가 있음
  - 기존에는 고정된 형식만 지원해 scope 사용 여부를 바꾸기 어려웠음

  ## What
  - `.ai-gitgen.yml` 설정 파일을 읽어 `ConventionConfig`를 적용하도록 추가함
  - `main.py`에 `--config` 옵션과 설정 로딩 로직을 추가함
  - `src/prompts.py`에서 `use_scope` 값에 따라 커밋/PR 제목 포맷을 동적으로 생성하도록 변경함

  ## How to Test
  - `.ai-gitgen.yml`에 `use_scope: true/false`를 넣고 커밋/PR 생성 결과의 제목 형식을 확인함
  - `--config` 경로를 지정했을 때 설정이 정상 반영되는지 확인함
  - 설정 파일이 없거나 비어 있어도 기본 포맷으로 동작하는지 확인함
  ```
- **적용 후 (`uv run python main.py pr --config ./.ai-gitgen.yml`)**:
  ```text
  --- PR Title ---
  feat(prompts): PR/커밋 제목 스코프 규칙과 설정 로딩 추가

  --- PR Body ---
  ## Why
  - PR과 커밋 제목 형식을 저장소별 규칙에 맞게 유연하게 적용할 수 있도록 해요.
  - 설정 파일이 있으면 스코프 포함 여부를 자동으로 반영해 메시지 생성 일관성을 높이려는 목적이에요.

  ## What
  - `.ai-gitgen.yml` 설정 파일을 읽어 `ConventionConfig`를 로드하도록 추가했어요.
  - `main.py`에 `--config` 옵션을 추가해 사용자 정의 설정 경로를 받을 수 있게 했어요.
  - `src/prompts.py`에서 커밋/PR 프롬프트의 제목 형식을 스코프 포함 여부에 따라 동적으로 바꾸도록 수정했어요.

  ## How to Test
  - `./.ai-gitgen.yml` 파일을 두고 `use_scope` 값을 바꿔가며 PR/커밋 제목 형식이 달라지는지 확인해요.
  - `python main.py pr --config ./.ai-gitgen.yml` 실행 후 생성되는 프롬프트에 스코프 형식이 반영되는지 확인해요.
  - `python main.py commit --config ./.ai-gitgen.yml` 실행 후 커밋 제목 형식이 설정값에 맞는지 확인해요.

  ## Checklist
  - [ ] 로컬 실행 확인
  ```

---

### 실제 리포지토리에 적용하여 PR 1건 완성하기

#### 적용 대상 및 PR 링크
- **대상 리포지토리**: https://github.com/wasw2123/cds-b2-1
- **작업 브랜치**: `fix/print_msg` → `main` (병합 완료, 머지 커밋 `1b1c336`)
- **완성된 PR 링크**: https://github.com/wasw2123/cds-b2-1/pull/1

#### 실제 코드 수정 내용
- `budget_app/cli.py` (+8줄): `list`와 `search` 명령 실행 시 조회 결과가 비어 있으면 아무 출력도 되지 않던 문제를 개선하기 위해 `found` 플래그를 추가하고, 결과가 없을 때 `[데이터 없음]`을 출력하도록 수정
- `uv.lock` (+8줄): `uv` 실행 시 생성된 프로젝트 의존성 잠금 파일 반영

#### 본 도구 실행 결과 (AI 초안 원문)

1. **커밋 메시지 생성 (`commit`)**
   ```text
   $ uv run --project /Users/yimiro/Desktop/cds/cds-b3-2 \
       python /Users/yimiro/Desktop/cds/cds-b3-2/main.py commit \
       --config /Users/yimiro/Desktop/cds/cds-b3-2/.ai-gitgen.yml
   [INFO] Git Status 수집 완료. 2개 파일 변경 감지
   [INFO] Git diff 수집 완료. 36줄
   [INFO] 마스크 처리된 횟수: 0회
   [INFO] 최종 적용 라인: 36줄
   [INFO] 제외된 파일 수: 0개
   [INFO] AI API 요청 중...
   [DONE] 생성 완료 (AI API 호출 횟수: 1회)

   --- Commit Message ---
   fix(cli): 빈 조회 시 데이터 없음 출력

   - budget_app/cli.py에서 list/search 결과가 없을 때 `[데이터 없음]`을 출력하도록 수정했어요.
   - uv.lock은 의존성 잠금 상태를 갱신했어요.
   ----------------------
   ```

2. **PR 제목/본문 생성 (`pr`)**
   ```text
   $ uv run --project /Users/yimiro/Desktop/cds/cds-b3-2 \
       python /Users/yimiro/Desktop/cds/cds-b3-2/main.py pr \
       --config /Users/yimiro/Desktop/cds/cds-b3-2/.ai-gitgen.yml
   [INFO] 현재 브렌치: fix/print_msg
   [INFO] Git Status 수집 완료. 2개 파일 변경 감지
   [INFO] Git diff 수집 완료. 36줄
   [INFO] 마스크 처리된 횟수: 0회
   [INFO] 최종 적용 라인: 36줄
   [INFO] 제외된 파일 수: 0개
   [INFO] AI API 요청 중...
   [DONE] 생성 완료 (AI API 호출 횟수: 1회)

   --- PR Title ---
   fix(cli): 목록 조회 시 데이터 없음 메시지 추가

   --- PR Body ---
   ## Why
   - `list`와 `search` 결과가 없을 때 아무 출력도 없어 사용자에게 동작 결과가 전달되지 않았습니다.
   - 조회 결과가 비어 있는 경우에도 명확한 안내 메시지를 보여주기 위해 수정했습니다.

   ## What
   - `list` 명령에서 조회 결과가 없으면 `[데이터 없음]`을 출력하도록 추가했습니다.
   - `search` 명령에서도 검색 결과가 없을 때 동일한 안내 메시지를 출력하도록 추가했습니다.
   - 결과가 하나라도 출력되면 기존처럼 각 거래 내역을 표시하도록 유지했습니다.

   ## How to Test
   - `budget_app/cli.py`에서 `list` 명령을 실행해 데이터가 없을 때 `[데이터 없음]`이 출력되는지 확인해 주세요.
   - `search` 명령을 실행해 조건에 맞는 결과가 없을 때 `[데이터 없음]`이 출력되는지 확인해 주세요.
   - 결과가 있는 경우에는 기존과 동일하게 거래 내역이 출력되는지 확인해 주세요.

   ## Checklist
   - [ ] 로컬 실행 확인
   ```

#### 최종 적용 결과 및 "AI 초안 → 최종 PR" 변경점 요약
1. **PR 제목 유지**: AI 초안(`fix(cli): 목록 조회 시 데이터 없음 메시지 추가`)이 80자 제한과 `.ai-gitgen.yml`의 스코프 규칙(`fix(cli)`)을 정확히 만족하여 원문 그대로 최종 PR 제목으로 채택했습니다.
2. **PR 본문(`Why` / `What` / `How to Test`) 유지**: `budget_app/cli.py`의 `list`·`search` 빈 조회 분기와 테스트 시나리오가 실제 diff(`found` 플래그 기반 `[데이터 없음]` 출력)와 정확히 일치하여 수정 없이 반영했습니다.
3. **체크리스트 상태 갱신 (`- [ ]` → `- [x]`)**: AI 초안의 미완료 체크박스(`- [ ] 로컬 실행 확인`)를 실제 로컬 실행 테스트를 마친 뒤 완료 상태(`- [x] 로컬 실행 확인`)로 수정해 최종 PR에 반영했습니다.
4. **Safe Mode 동작 및 untracked 파일 관찰**: 새로 생성된 `uv.lock`은 untracked 상태여서 `git diff` 본문에는 포함되지 않아 Safe Mode 제외 파일 수에 `0개`로 집계되었지만, `git status` 파일 목록을 통해 AI가 커밋 메시지에 `uv.lock` 변경을 함께 언급한 점을 확인했습니다.
5. **수동 검토의 필요성 확인**: 실제 커밋(`20886a8`) 작성 시 복사·붙여넣기 과정에서 제목 첫 글자 `f`가 누락(`ix(cli): ...`)되는 실수가 발생해, AI 초안 생성 이후 최종 커밋·PR 등록 직전까지 사람이 직접 검토하는 단계가 중요함을 체감했습니다.
6. **최종 결과**: 생성한 PR #1(`https://github.com/wasw2123/cds-b2-1/pull/1`)이 `fix/print_msg`에서 `main`으로 정상 병합(`1b1c336`)되어 실제 개발 흐름 적용을 완료했습니다.
