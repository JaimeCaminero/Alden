import json
import logging

from alden.logging import JsonFormatter


def test_json_formatter_includes_safe_request_context() -> None:
    record = logging.LogRecord("alden", logging.INFO, __file__, 1, "done", (), None)
    record.request_id = "request-123"
    record.status = 200

    rendered = json.loads(JsonFormatter().format(record))

    assert rendered["request_id"] == "request-123"
    assert rendered["status"] == 200
