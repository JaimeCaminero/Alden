import httpx

from scripts.terminal_voice_chat import api_error_detail, parse_sse_events, stream_reply


def test_parse_sse_events_handles_multiple_events_and_comments() -> None:
    lines = [
        ": keep-alive",
        "event: response.started",
        'data: {"generation_id":"abc"}',
        "",
        "event: response.delta",
        'data: {"text":"Hola"}',
        "",
        "event: response.completed",
        'data: {"total_latency_ms":120}',
    ]

    assert list(parse_sse_events(lines)) == [
        ("response.started", {"generation_id": "abc"}),
        ("response.delta", {"text": "Hola"}),
        ("response.completed", {"total_latency_ms": 120}),
    ]


def test_parse_sse_events_joins_multiple_data_lines() -> None:
    assert list(
        parse_sse_events(["event: response.delta", 'data: {"text":', 'data: "Hola"}', ""])
    ) == [("response.delta", {"text": "Hola"})]


def test_stream_reply_prints_deltas_and_returns_completed_metrics(capsys) -> None:
    body = (
        'event: response.delta\ndata: {"text":"Hello"}\n\n'
        'event: response.completed\ndata: {"total_latency_ms":321}\n\n'
    )
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200, headers={"content-type": "text/event-stream"}, content=body
        )
    )

    with httpx.Client(base_url="http://alden.test", transport=transport) as client:
        answer, metrics = stream_reply(client, "conversation-1", "Hello")

    assert answer == "Hello"
    assert metrics == {"total_latency_ms": 321}
    assert capsys.readouterr().out == "ALDEN> Hello\n"


def test_api_error_detail_reads_streaming_problem_response() -> None:
    response = httpx.Response(
        503, json={"title": "No disponible", "detail": "Qwen todavía no responde."}
    )

    assert api_error_detail(response) == "No disponible: Qwen todavía no responde."
