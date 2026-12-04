from fastapi import FastAPI

from bondforge.api.routes.analytics import router as analytics_router
from bondforge.api.routes.demand import router as demand_router
from bondforge.api.routes.health import router as health_router
from bondforge.api.routes.market_data import curve_pricing_router, router as market_data_router
from bondforge.api.routes.pricing import router as pricing_router
from bondforge.api.routes.reports import router as reports_router
from bondforge.core.config import settings
from bondforge.core.errors import install_error_handlers
from bondforge.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging(settings.log_level)
    application = FastAPI(title=settings.app_name, version="0.1.0")
    application.include_router(health_router)
    application.include_router(pricing_router)
    application.include_router(analytics_router)
    application.include_router(demand_router)
    application.include_router(market_data_router)
    application.include_router(curve_pricing_router)
    application.include_router(reports_router)
    install_error_handlers(application)
    return application



