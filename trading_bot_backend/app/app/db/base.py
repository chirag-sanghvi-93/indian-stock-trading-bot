# Import all the models, so that Base has them before being
# imported by Alembic
from app.db.base_class import Base  # noqa
from app.models.user import User  # noqa
from app.models.smartapi_integration import SmartapiIntegration # noqa
from app.models.smartapi_stock_watchlist import SmartapiStockWatchlist # noqa
from app.models.instrumentlist_audit import SmartapiInstrumentListAudit # noqa
from app.models.smartapi_order import SmartapiOrder # noqa
from app.models.smartapi_trading_audit import SmartapiTradingAudit # noqa
