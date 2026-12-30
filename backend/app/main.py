"""The API. Everything needs a signed-in device except health and login."""

from fastapi import APIRouter, Depends, FastAPI

from app.auth import require_session
from app.routes import activities, auth, calendar, places, schedule, shifts

# The public docs page is off. `npm run types` reads the schema directly instead.
app = FastAPI(title="Daily dashboard", openapi_url=None)

public = APIRouter(prefix="/api")
public.include_router(auth.public)


@public.get("/health")
def health() -> str:
    return "ok"


private = APIRouter(prefix="/api", dependencies=[Depends(require_session)])
for module in (auth, places, shifts, activities, calendar, schedule):
    private.include_router(module.router)

app.include_router(public)
app.include_router(private)
