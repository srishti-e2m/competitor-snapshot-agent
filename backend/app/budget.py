"""Conservative request budgeting for the model loop."""
import json


def request_token_bound(messages, system, tools):
    """Use UTF-8 bytes as a conservative text token estimate plus framing.

    Provider usage remains the source of actual billing metrics. The estimate
    reserves room for message framing and tool declarations before each call.
    """
    def encode(value):
        if hasattr(value, 'model_dump_json'):
            return value.model_dump_json(exclude_none=True)
        return json.dumps(value, ensure_ascii=False, default=str)

    return 1024 + sum(len(encode(x).encode('utf-8')) for x in [*messages, system, tools])
