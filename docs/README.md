# AI 기반 Git 커밋/PR 자동 생성기 학습 가이드

이 `docs/` 폴더는 **"내가 고친 코드 설명을 AI가 대신 써주는 도우미 만들기"** 미션을 스스로 이해하고 완성하기 위한 핵심 지식과 개발자 필수 기초를 정리한 학습 자료입니다.

---

## 문서 목차

| 순서 | 문서 | 핵심 내용 |
| :---: | :--- | :--- |
| 0 | [00-mission.md](./00-mission.md) | 미션 원문 보관, 요구사항 체크리스트, 전체 아키텍처 흐름 |
| 1 | [01-ai-api-and-parameters.md](./01-ai-api-and-parameters.md) | REST API 원리, AI API 요청/응답 구조, 파라미터(`temperature`, `max_tokens`), 예외 처리와 비용 관리 |
| 2 | [02-git-and-cli-automation.md](./02-git-and-cli-automation.md) | `subprocess`로 Git 명령 연동하기, `git diff`의 함정들, Python CLI(`argparse`)와 환경변수 설계 |
| 3 | [03-prompt-engineering-and-validation.md](./03-prompt-engineering-and-validation.md) | 커밋/PR 실무 컨벤션, 프롬프트 설계 원칙, AI 출력 검증(Validation) 및 후처리 전략 |
| 4 | [04-security-and-dev-fundamentals.md](./04-security-and-dev-fundamentals.md) | 민감정보 마스킹(Safe Mode), 모듈 분리, 타입 힌트, Mock 테스트, 좋은 README와 셀프 점검 질문 |
| 5 | [05-openai-gateway-api-and-uv-guide.md](./05-openai-gateway-api-and-uv-guide.md) | **맞춤 심화**: 교육장 AI Gateway(`copa.codyssey.kr`) OpenAI 호환 GPT REST API(`httpx`), 모델/차감 배수, `uv`, `pytest`+`MockTransport`, 보너스 과제 팁 |
| 6 | [06-implementation-guide.md](./06-implementation-guide.md) | **실전 구현 가이드**: 정답 코드 없이 스스로 완성하는 Step 0 ~ Step 7 파일 구조, 함수 시그니처(뼈대), TODO 체크리스트 |
| 7 | [07-retrospective-and-key-takeaways.md](./07-retrospective-and-key-takeaways.md) | **프로젝트 회고 & 핵심 정리**: 잘한 점, 실제 발생 버그 7가지 복기, 과제 목표 5가지 핵심 정리, 다음 레벨업 포인트 |

---

## 추천 학습 & 구현 로드맵 (40시간 기준)

처음부터 완벽한 코드를 한 번에 짜려고 하면 막히기 쉽습니다. **작게 동작하는 버전(MVP)**을 먼저 만들고, 기능을 하나씩 덧붙이는 방식을 추천합니다.

```mermaid
flowchart LR
    A["1단계: 개념 학습<br/>docs 01~04 읽기"] --> B["2단계: Git 수집기<br/>status/diff 출력"]
    B --> C["3단계: AI API 연동<br/>단순 요청/응답 성공"]
    C --> D["4단계: 프롬프트 & 검증<br/>commit/pr 양식 맞추기"]
    D --> E["5단계: 안정화 & 보안<br/>safe-mode, 예외처리, CLI 옵션"]
    E --> F["6단계: 문서화 & 보너스<br/>README, 테스트, 실제 PR 적용"]
```

1. **1단계 — 개념 파악 (약 6~8시간)**
   - `00-mission.md`로 요구사항과 제약사항을 정확히 파악합니다.
   - `01`~`04` 문서를 읽으며 HTTP/REST API, `subprocess`, 프롬프트 구조, 정규표현식 마스킹 개념을 익힙니다.
2. **2단계 — Git 변경 사항 수집 구현 (약 4~5시간)**
   - Python으로 `git status`, `git diff` 결과를 문자열로 받아 터미널에 출력합니다.
   - 변경 사항이 없을 때 / Git 저장소가 아닐 때의 예외 처리를 먼저 만듭니다.
3. **3단계 — AI API 최소 연동 (약 5~6시간)**
   - 환경변수에서 API Key를 읽고, AI API에 간단한 요청을 보내 응답을 출력합니다.
   - 인증 실패, 네트워크 오류, 타임아웃 시 사용자 친화적인 에러 메시지를 출력합니다.
4. **4단계 — CLI 구조화 & 프롬프트/검증 구현 (약 8~10시간)**
   - `commit` / `pr` 서브커맨드와 `--model`, `--temperature`, `--max-tokens` 옵션을 구현합니다.
   - 커밋 제목(50/72자), PR 제목(80자), PR 본문(`Why` / `What` / `How to Test` + 불릿) 규칙을 프롬프트와 검증 로직으로 보장합니다.
5. **5단계 — Safe Mode & 리팩토링 (약 5~6시간)**
   - `--safe-mode` 옵션으로 민감정보(API Key, 이메일 등) 마스킹 및 diff 길이/파일 수 제한을 적용합니다.
   - 역할별로 모듈을 분리하고, 단위 테스트(API 호출 없이 동작하는 테스트)를 작성합니다.
6. **6단계 — README 작성, GitHub Push & 보너스 과제 (약 6~8시간)**
   - 누구나 보고 실행할 수 있는 `README.md`를 작성하고 GitHub에 push합니다.
   - 여유가 있다면 보너스 과제(실제 리포지토리 PR 작성, 컨벤션 커스터마이징, safe-mode 고도화)에 도전합니다.
