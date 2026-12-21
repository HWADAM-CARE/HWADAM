"""모델 호출이 LangSmith 에 어떤 모양으로 남는지 본다. 실제로 보내지는 않는다."""
from unittest.mock import MagicMock, patch

import pytest
from langsmith import Client
from langsmith.run_helpers import trace, tracing_context

from services.llm.client import LLMClient, LLMImage, LLMRole


@pytest.fixture
def 기록들():
    """보내려던 기록을 모은다. 끝날 때의 내용이 시작 때의 내용을 덮는다."""
    모은_것: dict = {}
    client = MagicMock(spec=Client)
    client.create_run.side_effect = lambda **값: 모은_것.setdefault(str(값["id"]), {}).update(값)
    client.update_run.side_effect = lambda run_id=None, **값: (
        모은_것.setdefault(str(run_id), {}).update(값)
    )
    with tracing_context(enabled=True, client=client):
        yield 모은_것


@pytest.fixture
def 모델():
    with patch("services.llm.client.OpenAI") as mock_openai_cls:
        create = mock_openai_cls.return_value.chat.completions.create
        create.return_value = MagicMock(
            choices=[MagicMock(message=MagicMock(content="hello"))],
            usage=MagicMock(prompt_tokens=120, completion_tokens=30),
        )
        yield create


def _클라이언트():
    return LLMClient(model="m", base_url="http://x", api_key="비밀키", role=LLMRole.NORMALIZE)


@pytest.mark.asyncio
async def test_records_prompt_answer_model_and_tokens(기록들, 모델):
    assert await _클라이언트().chat("s", "u", temperature=0.2) == "hello"

    [기록] = 기록들.values()
    assert 기록["run_type"] == "llm"
    assert 기록["inputs"]["messages"] == [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "u"},
    ]
    assert 기록["inputs"]["temperature"] == 0.2
    assert 기록["outputs"] == {"output": "hello"}
    메타 = 기록["extra"]["metadata"]
    assert (메타["role"], 메타["ls_model_name"]) == ("normalize", "m")
    assert 메타["usage_metadata"] == {"input_tokens": 120, "output_tokens": 30, "total_tokens": 150}
    assert "비밀키" not in str(기록)


@pytest.mark.asyncio
async def test_photo_bytes_are_not_recorded_but_still_sent(기록들, 모델):
    await _클라이언트().chat("s", "u", images=[LLMImage(b"\xff\xd8\xff", "image/jpeg")])

    [기록] = 기록들.values()
    assert 기록["inputs"]["messages"][1]["content"] == "[사진 image/jpeg, 3바이트]\nu"
    assert "images" not in 기록["inputs"]
    assert "/9j/" not in str(기록) and "\\xff" not in str(기록)
    보낸_글 = 모델.call_args.kwargs["messages"][1]["content"]
    assert 보낸_글[0]["image_url"]["url"] == "data:image/jpeg;base64,/9j/"


@pytest.mark.asyncio
async def test_failed_call_is_recorded_with_error(기록들, 모델):
    모델.side_effect = RuntimeError("timeout")
    with pytest.raises(RuntimeError):
        await _클라이언트().chat("s", "u")

    [기록] = 기록들.values()
    assert "timeout" in 기록["error"]
    assert 기록["extra"]["metadata"]["ls_model_name"] == "m"
    assert "usage_metadata" not in 기록["extra"]["metadata"]


@pytest.mark.asyncio
async def test_call_goes_under_the_running_step(기록들, 모델):
    with trace("normalize") as 단계:
        await _클라이언트().chat_json("s", "u")

    [호출] = [기록 for 기록 in 기록들.values() if 기록["name"] == "LLMClient.chat"]
    assert str(호출["parent_run_id"]) == str(단계.id)


@pytest.mark.asyncio
async def test_nothing_is_recorded_when_off(기록들, 모델):
    with tracing_context(enabled=False):
        assert await _클라이언트().chat("s", "u") == "hello"
    assert 기록들 == {}
