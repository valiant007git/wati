import pytest
from unittest.mock import AsyncMock, MagicMock, patch


async def test_send_whatsapp_message_calls_twilio():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("app.twilio_client.httpx.AsyncClient", return_value=mock_client):
        with patch.dict("os.environ", {
            "TWILIO_ACCOUNT_SID": "ACtest123",
            "TWILIO_AUTH_TOKEN": "authtoken",
            "TWILIO_PHONE_NUMBER": "+15550000000",
        }):
            from app.twilio_client import send_whatsapp_message
            await send_whatsapp_message("+15551234567", "Hello!")

    mock_client.post.assert_called_once()
    call_args = mock_client.post.call_args
    assert "Messages.json" in call_args.args[0]
    data = call_args.kwargs["data"]
    assert data["To"] == "whatsapp:+15551234567"
    assert data["From"] == "whatsapp:+15550000000"
    assert data["Body"] == "Hello!"


async def test_send_whatsapp_message_raises_on_http_error():
    from httpx import HTTPStatusError

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock(
        side_effect=HTTPStatusError("error", request=MagicMock(), response=MagicMock())
    )

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("app.twilio_client.httpx.AsyncClient", return_value=mock_client):
        with patch.dict("os.environ", {
            "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_AUTH_TOKEN": "token",
            "TWILIO_PHONE_NUMBER": "+10000000000",
        }):
            from app.twilio_client import send_whatsapp_message
            with pytest.raises(Exception):
                await send_whatsapp_message("+15551234567", "Hi")
