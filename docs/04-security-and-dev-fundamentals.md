# 04. 보안(Safe Mode) & 초보 개발자가 꼭 알아야 할 실무 기초

이 문서는 미션의 보안 요구사항(`--safe-mode`)을 구현하는 원리와 함께, **이 과제를 "그냥 돌아가는 스크립트"가 아니라 "개발자다운 소프트웨어"로 완성하기 위해 알아두면 좋은 실무 기본기**를 정리했습니다.

---

## 1. 보안 & 민감정보 대응 (`--safe-mode`)

### 왜 `git diff`를 AI API로 보낼 때 조심해야 할까?
`git diff`에는 내가 방금 수정한 코드가 그대로 담겨 외부 서버(AI 제공사)로 전송됩니다. 실수로 아래와 같은 정보가 diff에 섞여 들어갈 수 있습니다.
- 테스트하다가 잠깐 코드에 적은 API Key (`sk-...`, `AIza...`, `ghp_...`)
- 데이터베이스 접속 비밀번호, JWT 시크릿, AWS 키 (`AKIA...`)
- 고객/팀원의 이메일 주소, 전화번호, 내부 사설 IP 주소
- `.env` 파일이나 인증서(`.pem`) 내용

외부 API로 전송된 민감정보는 로그나 학습/모니터링 파이프라인에 남을 위험이 있으므로, **전송 직전에 코드 레벨에서 필터링(Sanitization)**하는 안전장치가 필요합니다.

### Safe Mode의 2가지 핵심 축

#### (A) 정규표현식(Regex) 기반 민감정보 마스킹
Python 표준 라이브러리 `re`를 사용해 특정 패턴을 `[REDACTED_API_KEY]` 같은 토큰으로 치환합니다.

```python
import re

MASK_PATTERNS = [
    # 예: OpenAI / GitHub / Google / AWS 키 패턴
    (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{35}"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "[REDACTED_AWS_KEY]"),
    # 예: KEY=value, SECRET="...", PASSWORD='...' 형태 및 Bearer 토큰
    (re.compile(r'(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*["\']?([^\s"\']+)["\']?'), r"\1=[REDACTED]"),
    (re.compile(r'(?i)(Bearer\s+)[A-Za-z0-9._\-]+'), r"\1[REDACTED_TOKEN]"),
    # 예: 이메일 주소
    (re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "[REDACTED_EMAIL]"),
]
```

> **주의**: 정규표현식은 100% 완벽하지 않습니다(오탐/미탐 존재). 그래서 마스킹을 했더라도 *"몇 건의 민감정보가 마스킹되었다"*고 로그로 알려주고, 최종 결과는 항상 사용자가 눈으로 검토하도록 안내해야 합니다.

#### (B) Diff 전송량 제한 & 민감/노이즈 파일 제외
- **제외 파일(Ignore list)**: `.env`, `*.pem`, `*.key`, `uv.lock`, `package-lock.json`, 바이너리 파일 등은 애초에 diff 전송 대상에서 빼는 것이 보안과 비용(토큰) 양쪽 모두에 좋습니다.
- **전송량 제한 정책(예시)**:
  - 최대 파일 수: `10개 파일` 초과 시 나머지 파일은 파일명 목록만 요약하고 본문 diff 생략
  - 최대 줄 수: `200줄` 초과 시 앞부분 200줄만 전송하고 `... (이하 N줄 생략됨)` 표시
- **보너스 과제 3 팁**: 이 숫자 기준(`--max-files`, `--max-lines`)을 옵션으로 조절할 수 있게 만들고, `--safe-mode` ON/OFF 시 실제 전송되는 diff가 어떻게 달라지는지 비교 기록을 남기면 완벽합니다.

---

## 2. 초보 개발자를 위한 실무 기본기 5가지

### 1) 관심사 분리 (Separation of Concerns) — 파일을 역할별로 나누기
처음에는 `main.py` 한 파일에 300줄을 다 쓰기 쉽습니다. 하지만 **역할별로 모듈을 나누면** 버그를 찾기도 쉽고, 테스트하기도 쉽고, 나중에 모델을 바꾸거나 기능을 추가할 때 훨씬 편합니다.

추천 디렉토리 구조 예시:
```text
cds-b3-2/
├── main.py              # CLI 진입점 (argparse 파싱 + 전체 흐름 오케스트레이션)
├── src/ (또는 gitgen/)
│   ├── git_client.py    # git status, git diff, branch 수집 전담
│   ├── sanitizer.py     # --safe-mode 마스킹 및 파일/줄 수 제한 전담
│   ├── prompts.py       # commit / pr 시스템·유저 프롬프트 조립 전담
│   ├── ai_client.py     # REST API 호출, 파라미터 전달, 예외 처리 전담
│   └── validator.py     # 길이/섹션/불릿 검증 및 후처리 전담
├── tests/               # 단위 테스트 (pytest)
├── docs/                # 학습 및 설계 문서
├── .env.example         # 환경변수 템플릿 (실제 키 값 비움)
├── pyproject.toml       # 프로젝트 메타데이터 및 의존성 관리
└── README.md            # 사용 가이드 문서
```

### 2) 현대적인 Python 습관 (`uv`, `pyproject.toml`, Type Hints, `dataclass`)
현재 이 프로젝트는 이미 `pyproject.toml`과 `.venv`(Python 3.13)가 구성되어 있습니다.
- **의존성 관리**: 패키지를 추가할 때 그냥 전역 `pip install` 하지 말고 가상환경(`.venv`) 안에서 `uv add httpx`처럼 관리하면 `pyproject.toml`에 자동 기록되어 다른 PC에서도 똑같이 실행할 수 있습니다.
- **타입 힌트(Type Hints)**: 함수 인자와 반환값에 타입을 적으면 코드만 봐도 데이터 흐름이 보이고, 에디터가 오타와 버그를 미리 잡아줍니다.
  ```python
  def truncate_diff(diff_text: str, max_lines: int = 200) -> tuple[str, bool]:
      ...
  ```
- **`dataclass`**: Git 수집 결과(`status`, `diff`, `branch`, `changed_files`)처럼 함께 다니는 값들을 딕셔너리 대신 `@dataclass`로 묶으면 키 오타(`result["brach"]`)를 원천 차단할 수 있습니다.

### 3) API 돈 안 쓰고 테스트하기 (`pytest` & Mocking)
초보자가 가장 많이 하는 실수: 코드 한 줄 고칠 때마다 실제 AI API를 호출해서 테스트함 → 느리고, 비용이 들고, 인터넷 없으면 테스트 불가!

**핵심 전략**: 순수 로직과 외부 연동(Git/AI API)을 분리하세요.
- `sanitizer.py` (정규식 마스킹, 200줄 자르기): 문자열 입력 → 문자열 출력이므로 **API 없이 0.01초 만에 테스트 가능!**
- `validator.py` (72자 초과 검증, `Why/What/How to Test` 섹션·불릿 검증): 가짜 응답 문자열을 넣어 **API 없이 테스트 가능!**
- `ai_client.py` (HTTP 401, 429, 타임아웃 처리): `unittest.mock.patch`로 가짜 응답/예외를 주입해 **실제 에러를 억지로 일으키지 않고도 예외 처리가 잘 되는지 검증 가능!**

### 4) 실무처럼 Git 사용하기 (이 미션 자체가 연습 무대!)
미션 최종 결과물에 **"커밋 히스토리와 브랜치 작업 흐름을 확인할 수 있다"**가 포함되어 있습니다.
- 모든 코드를 `main` 브랜치에 `"최종 완성"` 커밋 1개로 올리지 마세요!
- 기능 단위로 브랜치를 나누고 작게 커밋하는 흐름을 연습해 보세요:
  1. `feat/git-collector`: Git status/diff 수집 구현
  2. `feat/ai-client`: AI API 연동 및 예외 처리
  3. `feat/prompt-validator`: 커밋/PR 프롬프트 & 검증 로직
  4. `feat/safe-mode`: 마스킹 및 diff 제한
  5. `docs/readme`: README 작성
- 심지어 도구가 동작하기 시작하면 **내가 만든 도구로 내 프로젝트의 커밋 메시지와 PR 설명을 만들어 보는 것(Dogfooding)**이 최고의 검증입니다!

### 5) 좋은 `README.md` 작성 요령
`README.md`는 다른 개발자가 이 프로젝트를 처음 만났을 때 읽는 얼굴입니다.
**"이 코드를 처음 보는 사람이 내 컴퓨터가 아닌 새 컴퓨터에서 3분 안에 실행할 수 있을까?"** 기준으로 작성하세요.
- 한 줄 소개 + 주요 기능
- 사전 요구사항 (Python 3.10+, Git, AI API Key)
- 설치 방법 (복사-붙여넣기로 바로 실행 가능한 명령어)
- 환경변수 설정 방법 (`macOS/Linux`의 `export`, 필요 시 `Windows` 안내)
- CLI 옵션 표 (`--model`, `--temperature`, `--max-tokens`, `--safe-mode` 등)
- 실제 실행 명령어와 터미널 출력 예시 (commit / pr / 에러 상황)
- 보안(민감정보 마스킹·Safe Mode) 및 비용(호출 횟수 제한·권장 사용법) 주의사항

---

## 3. 과제 목표 5가지 셀프 점검 질문 (구현 후 스스로 답해보기)

과제를 마친 뒤, 아래 5개 질문에 화면을 보지 않고 **내 말로 1~2분 안에 설명할 수 있다면** 이 미션의 목표를 100% 달성한 것입니다.

1. **REST API 연동**: *"내 CLI가 `python main.py commit`을 실행했을 때, AI 서버로 어떤 HTTP 요청(URL, Header, Body)이 날아가고, 응답에서 무엇을 꺼내며, 401/429/타임아웃이 나면 어떻게 처리하나요?"*
2. **파라미터 이해**: *"왜 커밋 메시지 생성에서 `temperature`를 낮게(0.2~0.3) 두었나요? `max_tokens`를 너무 작게 주면 PR 생성에서 어떤 문제가 생기나요?"*
3. **Git 자동화**: *"Python에서 `git status`와 `git diff`를 어떻게 실행해서 받아왔나요? `git diff`와 `git diff --staged`, 그리고 untracked 파일은 어떤 차이가 있나요?"*
4. **프롬프트 설계**: *"System 프롬프트와 User 프롬프트에 각각 무엇을 넣었나요? 원하는 커밋/PR 양식이 잘 나오도록 어떤 장치를 넣었나요?"*
5. **검증과 보안**: *"AI가 72자를 넘기거나 `How to Test`를 빼먹으면 코드가 어떻게 잡아내나요? 그리고 `git diff`에 API Key나 수만 줄짜리 lock 파일이 들어 있으면 어떻게 방어하나요?"*
