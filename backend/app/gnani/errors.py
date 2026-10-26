class SpeechError(Exception):
    """Sanitized error; never includes provider response bodies or credentials."""

    def __init__(self, code: str, status_code: int | None = None):
        super().__init__(code)
        self.code = code
        self.status_code = status_code
