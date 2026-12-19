"""Role-based access middleware."""

from urllib.parse import urlencode

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, Response


ALLOWED_ROLES = {"user", "admin"}

PUBLIC_EXACT_PATHS = {
    "/login",
    "/health",
}

PUBLIC_PREFIXES = (
    "/static/",
)


class RoleRequiredMiddleware(BaseHTTPMiddleware):
    """
    Запрещает доступ к страницам без выбранной роли.

    SessionMiddleware должен быть внешним middleware,
    чтобы здесь был доступен request.session.
    """

    async def dispatch(
        self,
        request: Request,
        call_next
    ) -> Response:

        path = request.url.path

        # Страницы, доступные без авторизации.
        is_public = (
            path in PUBLIC_EXACT_PATHS
            or path == "/static"
            or path.startswith(PUBLIC_PREFIXES)
        )

        if is_public:
            return await call_next(request)

        # Получаем роль из сессии.
        role = request.session.get("role")

        # Проверяем, выбрана ли допустимая роль.
        if role not in ALLOWED_ROLES:

            # Для API возвращаем JSON с ошибкой.
            if path.startswith("/api/"):
                return JSONResponse(
                    {
                        "detail": (
                            "Для доступа к сервису сначала "
                            "выберите роль на странице входа."
                        )
                    },
                    status_code=401,
                )

            # Для обычных страниц перенаправляем на вход.
            requested_path = request.url.path

            if request.url.query:
                requested_path = (
                    f"{requested_path}?{request.url.query}"
                )

            login_url = "/login?" + urlencode({
                "next": requested_path
            })

            return RedirectResponse(
                url=login_url,
                status_code=303
            )

        return await call_next(request)