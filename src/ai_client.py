from dataclasses import dataclass
import os

from dotenv import load_dotenv
import httpx



DEFAULT_MODEL = "gpt-5.4-mini"
DEFAULT_BASE_URL = "https://copa.codyssey.kr/v1"

class AIClientError(Exception):
    """
    API 키, 네트워크 오류, HTTP 상태 코드 오류 시 발생시키는 예외
    """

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

load_dotenv()

def get_api_key() -> str:
    ai_api_key = os.getenv("AI_API_KEY")

    if not ai_api_key:
        raise AIClientError("ai api key 값이 비어있습니다.")

    return ai_api_key


def gen_completion(sys_prompt: str, user_prompt: str, config: AIRequestConfig, client: httpx.Client | None = None) -> AIResponse:
    """
    OpenAI 호환 /chat/completions 엔드포인트를 1회 호출해서 AIResponse 반환
    """

    api_key = get_api_key()
    base_url = os.getenv("AI_API_BASE_URL") or DEFAULT_BASE_URL
    if not base_url:
        raise AIClientError("base_url이 설정돼 있지 않습니다.")
    url = base_url.rstrip("/") + "/chat/completions"
    header = {"Authorization": f"Bearer {api_key}"}
    json = {
            "model": f"{config.model}",
            "messages": [
                {"role": "system", "content": f"{sys_prompt}"},
                {"role": "user", "content": f"{user_prompt}"},
                ],
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
        }

    post = client.post if client is not None else httpx.post

    try:
        response = post(url=url, headers=header, json=json, timeout=config.timeout)
        if 200 != response.status_code:
            try:
                msg = response.json().get("error", {}).get("message", response.text)
            except ValueError:
                msg = response.text

            raise AIClientError(f"[status code: {response.status_code}] {msg}")
    
    except httpx.TimeoutException:
        raise AIClientError("응답 시간 초과하였습니다.")
    except httpx.RequestError:
        raise AIClientError("네트워크 연결에 실패하였습니다.")

    data = response.json()
    model = data.get("model", "")
    choice = data["choices"][0]
    content = choice["message"]["content"]
    finish_reason = choice.get("finish_reason")

    usage = data.get("usage", {})
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)

    return AIResponse(
        content=content,
        model=model,
        finish_reason=finish_reason,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens
    )
