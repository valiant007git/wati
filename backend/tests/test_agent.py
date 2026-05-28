from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from app.agent import generate_reply, build_system_prompt
from app.models import Business, FAQ, Message


def _make_business(prompt: str = "You help customers.") -> Business:
    return SimpleNamespace(system_prompt=prompt)


def _make_faq(q: str, a: str) -> FAQ:
    return SimpleNamespace(question=q, answer=a)


def _make_message(role: str, content: str) -> Message:
    return SimpleNamespace(role=role, content=content)


def test_build_system_prompt_no_faqs():
    b = _make_business("You are Acme assistant.")
    result = build_system_prompt(b, [])
    assert result == "You are Acme assistant."


def test_build_system_prompt_with_faqs():
    b = _make_business("You are Acme assistant.")
    faqs = [_make_faq("Hours?", "9-5"), _make_faq("Location?", "Main St")]
    result = build_system_prompt(b, faqs)
    assert "Frequently Asked Questions" in result
    assert "Q: Hours?\nA: 9-5" in result
    assert "Q: Location?\nA: Main St" in result


def test_build_system_prompt_no_system_prompt():
    b = _make_business(None)
    result = build_system_prompt(b, [])
    assert result == "You are a helpful assistant."


async def test_generate_reply_calls_claude():
    b = _make_business("You help.")
    history = [_make_message("user", "Hello"), _make_message("assistant", "Hi!")]
    new_message = "What are your hours?"

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="We are open 9-5.")]

    with patch("app.agent.anthropic_client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        reply = await generate_reply(b, [], history, new_message)

    assert reply == "We are open 9-5."
    mock_client.messages.create.assert_called_once()
    call_kwargs = mock_client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == "claude-sonnet-4-6"
    assert call_kwargs["messages"][-1] == {"role": "user", "content": "What are your hours?"}
    assert len(call_kwargs["messages"]) == 3  # 2 history + 1 new


async def test_generate_reply_returns_fallback_on_error():
    b = _make_business("You help.")

    with patch("app.agent.anthropic_client") as mock_client:
        mock_client.messages.create = AsyncMock(side_effect=Exception("API down"))
        reply = await generate_reply(b, [], [], "Hello?")

    assert reply == "Sorry, I'm unavailable right now. Please try again later."
