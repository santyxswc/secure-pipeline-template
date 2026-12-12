"""API de demostración para el pipeline de seguridad.

Es un objetivo pequeño y real para el DAST (ZAP): expone un contrato OpenAPI, valida la entrada
y responde con encabezados de seguridad. Reemplázala por tu propia aplicación.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="Secure Pipeline Template API",
    version="1.0.0",
    description="API mínima usada como objetivo del escaneo DAST.",
)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cache-Control": "no-store",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    # No revelar la tecnología del servidor.
    if "server" in response.headers:
        del response.headers["server"]
    return response


@app.exception_handler(Exception)
async def unhandled_error(_: Request, __: Exception) -> JSONResponse:
    # Nunca se devuelven trazas ni detalles internos al cliente.
    return JSONResponse(status_code=500, content={"detail": "Error interno"})


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"^[\w\s\-]+$")
    quantity: int = Field(ge=0, le=10_000)


_items: dict[int, Item] = {1: Item(name="ejemplo", quantity=3)}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
    item = _items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return item


@app.post("/items", response_model=Item, status_code=201)
def create_item(item: Item) -> Item:
    if len(_items) >= 1_000:
        raise HTTPException(status_code=429, detail="Límite alcanzado")
    _items[max(_items) + 1] = item
    return item
