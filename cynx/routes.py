"""Optional controller input API and overlay."""

import asyncio
from contextlib import asynccontextmanager
from importlib.resources import files


def create_router(context):
    """Provide controller input routes when the shared web host is available."""
    from fastapi import APIRouter
    from fastapi.responses import HTMLResponse

    router = APIRouter()
    router.cynthia_web_config_paths = ("cynx.api_enabled", "cynx.overlay_enabled")
    if "cyapi" not in getattr(context, "active_plugins", set()):
        return router
    api_enabled = context.config.get("cynx.api_enabled", True)
    overlay_enabled = context.config.get("cynx.overlay_enabled", True)
    if overlay_enabled and not api_enabled:
        router.cynthia_web_warnings = [
            "CyNX input overlay is disabled because its API is disabled."
        ]
    if not api_enabled:
        return router

    try:
        from cycapture.timing import SnapshotHistory, configured_delays
    except ModuleNotFoundError as error:
        if error.name not in {"cycapture", "cycapture.timing"}:
            raise
        history = None
    else:
        history = SnapshotHistory(
            context.uns, "pressed_buttons", *configured_delays(context.config)
        )

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(history.run()) if history is not None else None
        try:
            yield
        finally:
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    router = APIRouter(lifespan=lifespan)

    @router.get("/api/inputs")
    async def inputs(delayed: bool = False, feed: str = "web"):
        pressed = (
            history.read(delayed, feed)
            if history is not None
            else list(getattr(context.uns, "pressed_buttons", None) or [])
        )
        return {"pressed": pressed}

    if overlay_enabled:

        @router.get("/pane/inputs", response_class=HTMLResponse)
        async def overlay():
            directory = files("cynx").joinpath("site", "html")
            return (
                directory.joinpath("inputs.html")
                .read_text(encoding="utf-8")
                .replace(
                    "<!--PAD-->",
                    directory.joinpath("pad.html").read_text(encoding="utf-8"),
                )
            )

    router.cynthia_web_config_paths = (
        "cynx.api_enabled",
        "cynx.overlay_enabled",
        "cystream.delay_ms",
        "obsfeed.delay_ms",
        "obs.overlay_lag_ms",
    )
    return router
