# 05. 교육장 AI Gateway (OpenAI 호환 GPT API), `httpx`, `uv`, `pytest` 가이드

> 이 문서는 교육장 AI 게이트웨이(**`https://copa.codyssey.kr`**)의 **OpenAI 호환 Chat Completions API**를 `httpx`로 직접 호출하고, `uv`와 `pytest`로 미션(보너스 과제 포함)을 완성하기 위한 맞춤 실전 가이드입니다.

---

## 1. 교육장 AI Gateway & OpenAI 호환 API 이해하기

교육장에서는 OpenAI 본사 서버(`api.openai.com`)에 직접 붙는 대신, **AI Gateway(프록시 서버)**인 `https://copa.codyssey.kr`를 통해 `<virtual-key>`로 API를 호출합니다.

> **실무 상식**: 실제 회사에서도 보안·비용 통제·로그 관리를 위해 개발자가 OpenAI에 직접 붙지 않고 사내 LLM Gateway(LiteLLM 등)의 **OpenAI 호환 엔드포인트(`/v1/chat/completions`)**와 Virtual Key를 사용하는 경우가 매우 많습니다. 지금 배우는 방식이 실무 표준과 정확히 같습니다!

### 1) 엔드포인트와 필수 헤더
- **Public API Base URL**: `https://copa.codyssey.kr`
- **OpenAI 호환 Base URL**: `https://copa.codyssey.kr/v1`
- **Chat Completions Endpoint**: `POST https://copa.codyssey.kr/v1/chat/completions`
- **Headers**:
  - `Authorization: Bearer <virtual-key>` (환경변수 `AI_API_KEY`에서 읽어옴)
  - `Content-Type: application/json`

> **설계 팁**: Base URL을 코드에 박아두되 환경변수 `AI_API_BASE_URL`로 덮어쓸 수 있게(기본값: `https://copa.codyssey.kr/v1`) 만들어 두면, 나중에 개인 OpenAI API(`https://api.openai.com/v1`)로 전환할 때도 코드 수정 없이 바로 동작합니다.

### 2) 사용 가능한 GPT(OpenAI) CHAT 모델과 차감 배수

| 모델 ID | 표시 이름 | Modality | 차감 배수 | 파라미터 호환성 & 추천 용도 |
| :--- | :--- | :---: | :---: | :--- |
| **`gpt-5.4-mini`** | GPT-5.4 mini | CHAT | **0.5** | **기본값 강력 추천** (`temperature`, `max_tokens` 모두 정상 동작 확인 완료!) |
| `gpt-5-mini` | GPT-5 Mini | CHAT | **0.5** | 추론 계열 모델 — `temperature`, `max_tokens` 포함 시 `502 provider_error` 발생 (생략 시만 동작) |
| `gpt-5.4` | GPT-5.4 | CHAT | 1 | 복잡한 대규모 diff 요약이 필요할 때 |
| `gpt-5.5` | GPT-5.5 | CHAT | 2 | 최고 품질이 필요할 때 (차감 2배 주의) |

> **실전 테스트로 확인된 중요 사실**:
> - `gpt-5-mini`는 `temperature`나 `max_tokens`를 보내면 업스트림(OpenAI)에서 거부하여 게이트웨이가 `502 Provider returned an error`를 반환합니다.
> - 반면 **`gpt-5.4-mini`**는 차감 배수가 똑같이 `0.5`이면서 `temperature`와 `max_tokens` 파라미터가 모두 `200 OK`로 정상 동작합니다. 따라서 미션 요구사항(`--temperature`, `--max-tokens` 제어)을 만족하는 기본 모델로 **`gpt-5.4-mini`**를 사용합니다.

---

## 2. 요청(Request) & 응답(Response) 스펙

### 1) 요청 Body 구조
OpenAI Chat Completions 표준 포맷을 따릅니다. **`system` 역할도 `messages` 배열 안에** 들어갑니다.

```json
{
  "model": "gpt-5-mini",
  "messages": [
    {
      "role": "system",
      "content": "너는 시니어 개발자다. git status와 git diff를 보고 규칙에 맞는 커밋 메시지를 작성하라."
    },
    {
      "role": "user",
      "content": "[git status]\nM main.py\n\n[git diff]\n..."
    }
  ],
  "temperature": 0.2,
  "max_tokens": 600
}
```

> **중요! GPT-5 계열 파라미터 호환성 주의사항**
> OpenAI의 최신 GPT-5 계열 모델은 일부 모델/게이트웨이 설정에 따라 다음 차이가 있을 수 있습니다:
> 1. **`max_tokens` vs `max_completion_tokens`**: 구형 호환 파라미터 `max_tokens` 대신 `max_completion_tokens`를 요구할 수 있습니다. (게이트웨이가 자동 변환해 줄 수도 있지만, 만약 `400 Bad Request` 에러 메시지에 `max_completion_tokens`가 언급되면 필드명을 맞춰야 합니다.)
> 2. **`temperature` 제한**: 일부 추론형 GPT-5 모델은 `temperature` 커스텀 값(예: `0.2`)을 거부하고 기본값(`1`)만 허용할 수 있습니다.
> 3. **확인 방법**: 본격적으로 코드를 짜기 전에, 최소 요청 1번으로 `gpt-5-mini`와 `gpt-5.4-mini`에서 `temperature`, `max_tokens`가 정상 통과하는지 실제 게이트웨이 응답을 먼저 확인해 보세요!

### 2) 응답(Response) JSON 구조
정상(`HTTP 200 OK`) 응답은 아래와 같습니다.
```json
{
  "id": "chatcmpl-...",
  "object": "chat.completion",
  "model": "gpt-5-mini",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "feat: Git 변경 사항 수집 기능 추가\n\n- ..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 312,
    "completion_tokens": 85,
    "total_tokens": 397
  }
}
```
- **생성 텍스트 꺼내기**: `data["choices"][0]["message"]["content"]`
- **잘림 여부 확인(`finish_reason`)**:
  - `"stop"`: 정상 완료
  - `"length"`: **`max_tokens` 한도에 걸려 응답이 중간에 잘림!** → `[WARN] 응답이 max_tokens 제한으로 잘렸습니다.` 경고 출력 권장
  - `"content_filter"`: 안전 필터에 의해 차단됨
- **토큰 확인(`usage`)**: `prompt_tokens`, `completion_tokens`, `total_tokens`로 실제 입력/출력 비용 감각을 확인할 수 있습니다.

### 3) 주요 HTTP 에러 코드 대응

| HTTP 상태 코드 | 원인 | 사용자 안내 메시지 예시 |
| :---: | :--- | :--- |
| `400` | 잘못된 파라미터(`max_tokens`/`temperature` 비호환, 모델명 오타 등) | `[ERROR] 요청 파라미터가 올바르지 않습니다. 서버 응답을 확인하세요.` |
| `401` | `AI_API_KEY` (`<virtual-key>`)가 잘못되었거나 만료됨 | `[ERROR] API 인증에 실패했습니다. AI_API_KEY 값을 확인하세요.` |
| `403` | 해당 모델 접근 권한 없음 | `[ERROR] 선택한 모델에 접근 권한이 없습니다.` |
| `404` | 엔드포인트 URL 오타 또는 존재하지 않는 모델 ID | `[ERROR] API 경로 또는 모델 ID를 찾을 수 없습니다.` |
| `413` | diff가 너무 커서 요청 크기 초과 | `[ERROR] 입력 diff가 너무 큽니다. --safe-mode 옵션을 사용해 보세요.` |
| `429` | 호출 한도(Rate Limit) 또는 교육장 크레딧 소진 | `[ERROR] 요청 한도를 초과했거나 사용량이 부족합니다. 잠시 후 다시 시도하세요.` |
| `500 / 502 / 503` | 게이트웨이 또는 업스트림 AI 서버 일시 오류 | `[ERROR] AI 서버에 일시적인 오류가 발생했습니다. 잠시 후 다시 시도하세요.` |

### 4) `httpx`로 호출하는 최소 패턴 이해하기
교육장 예제에는 `requests`가 나와 있지만, 현대 Python에서는 **`httpx`**(동기/비동기 모두 지원, `MockTransport` 내장, 타입 힌트 우수)를 쓰면 테스트와 확장성이 훨씬 좋습니다.

```python
import httpx

url = f"{base_url.rstrip('/')}/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}
payload = {
    "model": model,
    "messages": [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ],
    "temperature": temperature,
    "max_tokens": max_tokens,
}

try:
    response = httpx.post(url, headers=headers, json=payload, timeout=30.0)
    response.raise_for_status()  # 4xx, 5xx이면 HTTPStatusError 발생
    data = response.json()
    content = data["choices"][0]["message"]["content"]
except httpx.TimeoutException:
    ...  # 응답 시간 초과 처리
except httpx.RequestError as exc:
    ...  # DNS 실패, 네트워크 연결 불가 처리
except httpx.HTTPStatusError as exc:
    ...  # exc.response.status_code와 exc.response.text/json()으로 상세 원인 출력
```

---

## 3. `uv`와 `pyproject.toml` 초보 가이드

현재 프로젝트 폴더(`cds-b3-2`)에는 이미 `.venv`, `.python-version(3.13)`, `pyproject.toml`이 준비되어 있습니다.

### 왜 가상환경(`.venv`)과 `pyproject.toml`을 쓸까?
- **가상환경(`.venv`)**: 프로젝트마다 독립된 Python 패키지 공간을 둡니다. 프로젝트 간 패키지 버전 충돌을 막아줍니다. (`.venv`는 **절대 Git에 커밋하지 않습니다** — `.gitignore`에 이미 제외됨)
- **`pyproject.toml`**: 이 프로젝트의 Python 버전과 의존성을 선언하는 설계도입니다.
- **`uv.lock`**: 설치된 패키지의 정확한 버전과 해시를 고정해 다른 PC에서도 동일하게 재현합니다.

### 자주 쓰는 `uv` 명령어 5개
```bash
# 1. 프로그램 실행에 필요한 라이브러리 추가 (pyproject.toml + .venv 자동 반영)
uv add httpx pyyaml python-dotenv

# 2. 개발/테스트 전용 라이브러리 추가
uv add --dev pytest

# 3. 가상환경 활성화 없이 프로젝트 Python으로 실행
uv run python main.py commit

# 4. 테스트 실행
uv run pytest

# 5. 다른 PC에서 저장소를 clone했을 때 환경 복원
uv sync
```

---

## 4. 크레딧 차감 0원으로 테스트하기 (`pytest` + `httpx.MockTransport`)

코드를 고칠 때마다 실제 게이트웨이를 호출하면 교육장 크레딧이 계속 차감되고, `401`/`429`/`500` 에러를 일부러 재현하기도 어렵습니다.

### 1) 순수 함수 테스트 (`sanitizer`, `validator`, `prompts`)
문자열을 받아 문자열/검증 결과를 반환하는 함수는 외부 통신이 없으므로 그냥 호출해 `assert`하면 됩니다.

```python
# tests/test_sanitizer.py 예시
from gitgen.sanitizer import mask_secrets

def test_mask_api_key_and_email():
    sample_diff = "+ API_KEY = 'sk-proj-abcdef1234567890abcdef'\n+ email = 'dev@example.com'"
    masked, count = mask_secrets(sample_diff)

    assert "sk-proj-" not in masked
    assert "dev@example.com" not in masked
    assert count >= 2
```

### 2) HTTP 호출 테스트 (`httpx.MockTransport`)
`httpx` 내장 `MockTransport`를 쓰면 실제 네트워크 없이 가짜 응답(`200`, `401`, `429` 등)을 즉시 돌려줄 수 있습니다.

```python
import httpx

def fake_handler(request: httpx.Request) -> httpx.Response:
    # 요청 URL과 Authorization 헤더가 올바른지 자동 검증!
    assert str(request.url) == "https://copa.codyssey.kr/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer test-key"
    return httpx.Response(
        status_code=200,
        json={
            "choices": [
                {
                    "message": {"role": "assistant", "content": "feat: 테스트 커밋 메시지"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60},
        },
    )

client = httpx.Client(transport=httpx.MockTransport(fake_handler))
# 이제 ai_client에 이 client를 넘기면 크레딧 차감 0원으로 테스트 완료!
```

> **의존성 주입(Dependency Injection) 팁**:
> `ai_client`가 내부에서 `httpx.post()`를 직접 고정 호출하는 대신, 선택 인자 `client: httpx.Client | None = None`을 받을 수 있게 설계하면 `MockTransport`를 끼워 **정상 응답, `finish_reason="length"` 잘림, `401`/`429`/`500`/타임아웃 예외 처리를 0.01초 만에 전부 테스트**할 수 있습니다.

---

## 5. 보너스 과제 3종을 위한 설계 미리보기

1. **보너스 1 (실제 이전 미션 리포지토리에 PR 작성)**:
   - `pr` 명령이 기본 `git diff` 외에 `--base main` (`git diff main...HEAD`)을 선택적으로 지원하면, 이미 커밋을 여러 개 쌓은 브랜치에서도 PR 초안을 깔끔하게 생성할 수 있습니다.
2. **보너스 2 (팀 컨벤션 커스터마이징)**:
   - 커밋 타입(`feat/fix/docs/...`), 스코프 사용 여부, PR 섹션/톤/체크리스트를 `ConventionConfig` dataclass로 분리해 두면 `.ai-gitgen.yml` 설정 파일이나 `--convention` 옵션을 손쉽게 붙일 수 있습니다.
3. **보너스 3 (Safe Mode 고도화)**:
   - `SafeModePolicy(max_files=10, max_lines=200, mask_secrets=True, exclude_patterns=[...])`로 정책을 구조화하고 CLI 옵션(`--max-files`, `--max-lines`)과 연결하면 ON/OFF 비교 증빙이 매우 깔끔해집니다.
