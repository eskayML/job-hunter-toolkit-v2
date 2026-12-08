from flask import request


class InvalidRequest(ValueError):
    pass


def payload():
    result = request.get_json(silent=True)
    if not isinstance(result, dict):
        raise InvalidRequest("Expected a JSON object.")
    return result


def text_field(data, name, *, required=False, limit):
    value = data.get(name, "")
    if not isinstance(value, str):
        raise InvalidRequest(f"{name} must be a string.")
    value = value.strip()
    if required and not value:
        raise InvalidRequest(f"{name} is required.")
    return value[:limit]


def option_list(data):
    options = data.get("options", [])
    if (
        not isinstance(options, list)
        or len(options) > 100
        or any(not isinstance(value, str) or not value.strip() or len(value) > 500 for value in options)
    ):
        raise InvalidRequest("options must be a list of up to 100 non-empty strings.")
    return options
