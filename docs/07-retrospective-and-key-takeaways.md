# 07. 프로젝트 회고 & 반드시 익혀야 할 핵심 정리

이 문서는 **AI 기반 Git 커밋/PR 자동 생성 CLI 도구(`cds-b3-2`)**를 처음부터 끝까지 직접 구현하고(필수 요구사항 + 보너스 과제 1·2·3 완주), 실제 다른 저장소(`cds-b2-1`) PR에 적용하기까지의 과정을 복기하며 정리한 **개인 맞춤형 회고 및 핵심 학습 노트**입니다.

---

## 1. 내가 잘한 점 (이번 프로젝트에서 돋보인 강점)

1. **요구사항과 경계 조건을 스스로 의심하고 따져본 설계 감각**
   - `git_client.py`에서 `base_branch`와 `staged_only`가 동시에 들어올 때 어떻게 동작해야 하는지 먼저 의문을 제기하고, Git의 커밋 전(`Staged/Unstaged`)과 커밋 후(`base_branch...HEAD`) 영역이 상호 배타적이라는 개념을 정확히 정리했습니다.
   - `sanitizer.py`에서 *"크기 제한(`limit_diff_size`)을 먼저 하고 마스킹(`mask_sensitive_data`)을 나중에 실행해야 버려질 줄에 정규표현식 연산을 낭비하지 않고, 실제 전송분 기준의 `masked_count`도 정확해진다"*는 파이프라인 최적화 포인트를 스스로 발견했습니다.
   - `validator.py`에서 확장자 목록(`.py`, `.md`) 하드코딩이 `Dockerfile`, `.gitignore` 같은 확장자 없는 파일을 처리하지 못한다는 한계를 짚어내고, `git_ctx.changed_files` 기반으로 개선했습니다.
2. **보안 기본값(Secure by Default) 사고방식**
   - `--safe-mode`를 수동으로 켜는 대신 **기본 ON + 끌 때만 `--no-safe-mode`**로 동작하도록 직접 방향을 정하고 `argparse.BooleanOptionalAction`을 적용했습니다.
   - 교육장 게이트웨이의 실제 키 접두사(`sk-cody-live-`)를 직접 확인해 정규표현식 마스킹 규칙에 반영했습니다.
3. **아키텍처 원리를 질문하며 이해하려는 태도**
   - 데이터는 `@dataclass` 클래스로 만들고 동작은 독립 함수(`def`)로 작성하는 구조에서 *"이건 객체지향인가? 왜 메서드로 만들지 않는가?"*를 질문하며, 상태(State)가 없는 데이터 변환 파이프라인에서 현대 Python이 선호하는 설계 패턴을 이해했습니다.
4. **사전 검증을 통한 API 트러블슈팅 경험**
   - 본격 구현 전에 `curl`로 게이트웨이 요청을 직접 검증해 `gpt-5-mini`의 `502 provider_error` 원인이 `temperature`/`max_tokens` 파라미터 미지원임을 확인했고, 차감 배수가 동일(0.5배)하면서 두 파라미터를 모두 정상 지원하는 `gpt-5.4-mini`를 기본 모델로 선정했습니다.
5. **실무 Git 워크플로우 실천**
   - 모듈별로 브랜치(`feat/git-client`, `feat/sanitizer`, `feat/ai-client`, `feat/prompts`, `feat/validator`, `feat/cli`, `feat/safe-mode-enhancement`, `feat/convention-config`)를 나누고 `--no-ff` 병합으로 히스토리를 유지했으며, 이전 미션 리포지토리(`cds-b2-1`)에 도구를 적용해 실제 PR #1 병합까지 완료했습니다.

---

## 2. 자주 실수했던 부분 & 반드시 교정해야 할 습관 (실제 버그 7가지 복기)

구현 과정에서 실제로 마주쳤던 오류들을 원인별로 정리했습니다. 다음 프로젝트에서 이 7가지만 의식해도 디버깅 시간이 크게 줄어듭니다.

### 1) 조건 분기 안에서의 변수 미정의 (`UnboundLocalError`)
- **발생 사례**:
  - `git_client.py`: `staged_only=True`일 때 `staged_diff`만 선언하고 `diff_text` 또는 `unstaged_diff`를 선언하지 않아 분기 밖에서 참조 오류 발생
  - `sanitizer.py`: `len(kept_lines) > max_lines`일 때만 `limited_lines` 생성 / `apply_safe_mode`에서 `exclude_files_count = 0` 초기화 누락
- **교정 규칙**: `if / elif / else` 바깥에서 사용할 변수는 **반드시 분기문 진입 전에 기본값으로 초기화**하거나, 모든 분기에서 **동일한 변수명**에 값을 대입합니다.

### 2) 문자열 글자 수와 줄 수 혼동 (`len(text)` vs `len(text.splitlines())`)
- **발생 사례**: `git_client.py`와 `sanitizer.py`에서 `diff_line_count = len(diff_text)`로 작성해 줄 수가 아니라 전체 문자 수가 계산됨
- **교정 규칙**: 문자열의 `len(s)`는 항상 **글자 수**입니다. 줄 수는 반드시 `len(s.splitlines())`로 계산합니다.

### 3) 값의 타입(Type) 혼동
- **발생 사례**:
  - `50 < title <= 72` (`str`과 `int` 직접 비교 → `len(title)` 필요)
  - `len(git_ctx.diff_line_count)` (이미 `int`인데 `len()` 호출)
  - `SanitizeResult.original_line_count = ...` (클래스 자체에 대입 → 인스턴스 `SanitizeResult(...)` 생성 필요)
  - `if body is None:` (`"\n".join(...).strip()`의 빈 결과는 `None`이 아니라 빈 문자열 `""` → `if not body:`)
  - `yaml.safe_load(args.config)` (경로 문자열 `"./.ai-gitgen.yml"`을 그대로 넘김 → `with path.open() as f:` 파일 객체를 넘겨야 함)
  - `convention=dict` (`build_commit_prompts`는 속성 접근을 하는 `ConventionConfig` 객체를 기대함)
  - `sanitized_diff=sanitize_res` (`SanitizeResult` 객체 전체가 아니라 `sanitize_res.sanitized_diff` 문자열을 넘겨야 함)
- **교정 규칙**: 변수를 넘기기 전에 *"이 변수의 타입이 `str`인가, `int`인가, `dict`인가, `dataclass` 인스턴스인가?"*를 항상 확인합니다.

### 4) Python 문법·제어 흐름의 함정
- **문자열 `or` 단락 평가**: `(".py" or ".md") in line`은 항상 `".py" in line`으로만 평가됨 → 여러 후보 중 하나라도 포함하는지 볼 때는 반드시 **`any(x in line for x in candidates)`** 사용
- **불변 문자열 `+` vs `+=`**: `sys_prompt + "..."`만 쓰면 결과가 저장되지 않음 → 반드시 **`+=`** 대입
- **중첩 `for`문의 `continue`**: 안쪽 `for`문의 `continue`는 바깥 `for`문을 건너뛰지 않음 → `any()`로 안쪽 루프를 없애거나 상태 플래그(`skip_current_file`) 활용
- **`@dataclass` 가변 기본값**: `list`나 `dict`를 `= [...]`로 바로 주면 `ValueError` 발생 → 반드시 **`field(default_factory=lambda: [...])`** 사용

### 5) 외부 API 호출 반복문의 상한 누락
- **발생 사례**: `main.py` 초안에서 `while not result.is_valid:`에 횟수 제한이 없고 검증 로직이 루프 밖에 있어 무한 API 호출 위험이 있었음
- **교정 규칙**: 비용이 발생하는 외부 API를 반복문 안에서 호출할 때는 반드시 **`while call_count < max_calls:`**처럼 명확한 횟수 상한을 먼저 걸고, 성공 시 `break`로 탈출합니다.

### 6) 식별자·문자열 오타 및 복사-붙여넣기 검수 누락
- **발생 사례**: `has_chages`, `validate_and_foramt_pr`, `result.erros`, `print[...]`, `striped_line("* ")`, `Bearer <{api_key}>` 꺾쇠 포함, `--- PR Title ---` 중복 출력, `cds-b2-1` 실제 커밋 복사 시 첫 글자 `f` 누락(`ix(cli)`)
- **교정 규칙**: 함수 작성 직후 짧은 명령으로 1회 실행 검증하고, 자동화된 정적 분석기(`ruff`, `mypy`)와 최종 육안 검수를 습관화합니다.

### 7) 자동화 단위 테스트(`pytest`) 생략
- **회고**: 이번에는 보너스 과제 집중을 위해 `tests/`를 생략했지만, 위 1·3·6번에 해당하는 버그 대부분은 `pytest`와 `httpx.MockTransport` 테스트 몇 줄만 실행해도 API 크레딧 0원으로 몇 초 만에 자동 검출할 수 있는 버그였습니다. 다음 프로젝트에서는 핵심 모듈부터 단위 테스트를 함께 작성하는 것을 권장합니다.

---

## 3. 이 프로젝트에서 반드시 익혀야 할 핵심 지식 (과제 목표 5가지 정리)

과제 평가나 면접에서 아래 5가지 질문이 나오면, **실제로 내가 작성한 코드와 트러블슈팅 경험을 근거로** 설명할 수 있어야 합니다.

### 핵심 1. AI API의 REST 연동 전체 흐름 (요청 → 응답 → 예외)
- **요청 구성**: `POST https://copa.codyssey.kr/v1/chat/completions`에 `Authorization: Bearer <AI_API_KEY>` 헤더와 `model`, `messages` (`system`, `user`), `temperature`, `max_tokens`를 JSON 본문으로 전송합니다 (`httpx`).
- **응답 처리**: 상태 코드 `200`일 때 `response.json()`에서 `choices[0]["message"]["content"]`로 생성 텍스트를 꺼내고, `finish_reason`(정상 종료 `stop` vs 토큰 제한 잘림 `length`)과 `usage`(`prompt_tokens`, `completion_tokens`)를 확인합니다.
- **예외 대응**:
  - 호출 전: `AI_API_KEY` 환경변수 누락 시 즉시 `AIClientError` 발생(Fail Fast)
  - 네트워크 단계: `httpx.TimeoutException`(응답 지연), `httpx.RequestError`(연결/DNS 실패) 분리 처리
  - HTTP 오류 단계: 상태 코드 `200`이 아닐 때 `response.json().get("error", {}).get("message", response.text)`로 원인 추출 (JSON이 아닐 경우 `ValueError` 예외 처리로 `response.text` 폴백)

### 핵심 2. 주요 파라미터(`temperature`, `max_tokens`, `model`)가 결과 품질에 미치는 영향
- **`temperature` (기본 `0.2`)**: 다음 토큰 선택 확률 분포의 무작위성을 제어합니다. 커밋 메시지와 PR 설명은 창의적인 글쓰기보다 **정해진 템플릿 준수와 diff 기반 사실 요약**이 중요하므로 낮은 값(`0.2`)을 사용해 일관성과 형식 안정성을 확보했습니다.
- **`max_tokens` (기본 `600`)**: AI가 생성할 **최대 출력 토큰 수** 상한입니다. 너무 작으면 PR 본문의 `How to Test` 섹션이 중간에 잘리고(`finish_reason="length"`), 너무 크면 불필요하게 장황해지고 비용과 응답 시간이 늘어납니다.
- **`model` (기본 `gpt-5.4-mini`)**: 교육장 게이트웨이에서 사전 테스트를 통해 `gpt-5-mini`는 `temperature`/`max_tokens` 전달 시 `502 provider_error`가 발생함을 확인했고, 차감 배수가 동일(0.5배)하면서 두 파라미터를 정상 지원하는 `gpt-5.4-mini`를 기본 모델로 채택했습니다.

### 핵심 3. Git 명령 실행 결과를 Python 프로그램에 연결하는 방식
- **안전한 실행**: `subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")`처럼 인자를 리스트로 전달해 Shell Injection을 방지하고, `returncode != 0`과 `FileNotFoundError`를 `GitError`로 일원화했습니다.
- **Git 영역별 diff 수집 전략**:
  - 커밋 전 기본 모드: `git diff --staged` + `git diff` 합산
  - 커밋 전 선택 모드(`--staged`): `git diff --staged`만 수집
  - 커밋 완료 후 PR 비교 모드(`--base main`): `git diff main...HEAD`와 `git diff --name-only main...HEAD` 수집
  - `git status --short`로 변경 파일 목록을 파악하고, 변경 사항이 없으면(`not git_ctx.has_changes`) API를 호출하지 않고 종료 코드 `0`으로 종료합니다.

### 핵심 4. 프롬프트 구성 원리 및 컨벤션 분리
- **역할과 데이터 분리**: 변하지 않는 역할·출력 형식·길이/섹션/금지 규칙은 `system` 메시지에, 매 실행마다 달라지는 브랜치명·변경 파일 목록·`git diff`는 `user` 메시지에 분리해 전달합니다.
- **코드와 설정 분리**: `ConventionConfig` 데이터클래스와 `.ai-gitgen.yml`(`--config`, `pyyaml`)을 분리해, 소스 코드를 수정하지 않고도 스코프 사용 여부(`use_scope`), 허용 커밋 타입, 문체(해요체), PR `## Checklist` 같은 팀 컨벤션을 즉시 교체할 수 있도록 설계했습니다.

### 핵심 5. 출력 형식 검증·다듬기 및 보안(Safe Mode)이 필요한 이유
- **출력 검증이 필요한 이유**: LLM 출력은 비결정적(Non-deterministic)이므로 프롬프트에 규칙을 적어 두더라도 코드블록(` ``` `)으로 감싸거나 제목 길이를 초과하거나 필수 섹션을 누락할 수 있습니다.
- **검증 및 보정 방식 (`src/validator.py`, `main.py`)**:
  - 후처리: `strip_code_fences()`로 코드펜스 제거, 커밋 제목 72자 / PR 제목 80자 초과 시 절단
  - 규칙 검증: 커밋 제목 길이(50자 권장/72자 최대), 실제 변경 파일명(`changed_files`) 언급, 불릿(`- `) 형식 검사 / PR `## Why`, `## What`, `## How to Test` 섹션 헤더 및 각 섹션 최소 1개 불릿 검사
  - 재요청: 검증 실패(`is_valid=False`) 시 구체적인 오류 목록(`result.errors`)을 프롬프트에 피드백으로 덧붙여 최대 `max_calls` 이내에서 재요청
- **Safe Mode (`src/sanitizer.py`)**: 외부 API로 코드가 전송되기 전 **① 민감·대용량 파일 블록 제외(`.env`, `uv.lock`, `.pem`, `.key` 등) → ② 파일 수(10개)·줄 수(200줄) 선행 제한 → ③ 6종 정규표현식 마스킹** 순서로 처리해 민감정보 유출과 토큰 낭비를 동시에 방어합니다.

---

## 4. 다음 프로젝트에서 추천하는 레벨업 포인트 3가지

1. **정적 분석 도구(`ruff`, `mypy`) 도입**: `uv add --dev ruff mypy`를 추가하면 `result.erros` 같은 속성 오타, `50 < title` 같은 타입 오류, 미사용 import를 코드를 실행하기 전에 에디터와 CI에서 즉시 잡아줍니다.
2. **단위 테스트(`pytest` + `httpx.MockTransport`) 습관화**: 순수 함수(`sanitizer`, `validator`)와 HTTP 예외 처리(`401`, `429`, `502`, `Timeout`)를 크레딧 0원으로 자동 검증하는 테스트를 모듈 작성과 동시에 만들어 보세요.
3. **CLI 패키징 경험 (`[project.scripts]`)**: `pyproject.toml`에 `[project.scripts]` 엔트리포인트를 추가하고 `uv tool install .`을 해보면, 어느 폴더에서나 긴 경로 없이 `ai-gitgen commit`처럼 일반 시스템 명령어처럼 실행할 수 있습니다.
