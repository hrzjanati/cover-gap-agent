"""Errors that are safe to show. The page translates them by code; the message is the fallback."""


class AppError(Exception):
    def __init__(self, code: str, message: str, **params: str | int):
        super().__init__(message)
        self.code = code
        self.params = params

    def payload(self) -> dict:
        return {"detail": str(self), "code": self.code, "params": self.params}
