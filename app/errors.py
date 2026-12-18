class AppError(Exception):
    pass


class UnauthorizedError(AppError):
    pass

class ForbiddenError(AppError):
    pass

class NotFoundError(AppError):
    pass

class ConflictError(AppError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


class BookingValidationError(AppError):
    def __init__(self, message: str, field: str,
                 code: str = "VALIDATION_ERROR"):
        self.code = code
        self.field = field
        super().__init__(message)


class InvalidRequestError(AppError):
    pass