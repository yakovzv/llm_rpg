from app.internal.pkg.models.routes import Routes
from app.internal.routes import game, test


__all__ = ["__routes__"]


__routes__ = Routes(
    routers=(
        test.router,
        game.router,
    ),
)
