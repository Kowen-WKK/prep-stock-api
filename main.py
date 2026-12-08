from errors import register_error_handlers
from fastapi import FastAPI
from logging_config import setup_logging
from routes import router as items_router
from routes_usage import router as usage_router
from routes_suggestions import router as suggestions_router

setup_logging()
app = FastAPI()
register_error_handlers(app)

@app.get("/health")
def health():
    return {"status": "ok", "service": "prep-stock-api"}

app.include_router(items_router)
app.include_router(usage_router)
app.include_router(suggestions_router)