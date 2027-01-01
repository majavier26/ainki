from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from app.routers import (
    auth,
    conversations,
    corrections,
    health,
    languages,
    me,
    notes,
    review,
    user_languages,
    word_lookups,
)
from app.settings import Settings, get_settings

THIRTY_DAYS = 30 * 24 * 60 * 60
WRITE_METHODS = frozenset({'POST', 'PUT', 'PATCH', 'DELETE'})


async def require_json_writes(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    # CSRF: with SameSite=Lax cookies, a cross-site form can only send form-encoded or plain
    # text bodies. Refusing any write that isn't JSON shuts that door.
    if request.method in WRITE_METHODS:
        content_type = request.headers.get('content-type', '')
        if content_type.split(';')[0].strip().lower() != 'application/json':
            return JSONResponse(
                {'detail': 'Send JSON with Content-Type: application/json'},
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            )
    return await call_next(request)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title='Language app API')

    app.middleware('http')(require_json_writes)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie='session',
        max_age=THIRTY_DAYS,
        same_site='lax',
        https_only=settings.cookie_secure,
    )

    for router in (
        health.router,
        auth.router,
        me.router,
        languages.router,
        user_languages.router,
        conversations.router,
        word_lookups.router,
        corrections.router,
        notes.router,
        review.router,
    ):
        app.include_router(router, prefix='/api')
    return app


app = create_app()
