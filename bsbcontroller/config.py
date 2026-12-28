def parse_requests(items: list[str | dict[str, int]]) -> dict[str, int | None]:
    """
    Convert list of requests from config to dict: name -> refresh interval (None for one-time read).

    A later item replaces the previous one with the same name.
    """
    requests: dict[str, int | None] = {}
    for item in items:
        for name, interval in (item.items() if isinstance(item, dict) else [(item, None)]):
            requests[name] = interval
    return requests
