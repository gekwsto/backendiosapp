"""Import every model so Base.metadata is complete for Alembic autogenerate
and for `Base.metadata.create_all()` in tests. Nothing else should import
this module — import the specific model module you need instead.
"""

from app.db.base import Base  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.birth_profile import BirthProfile  # noqa: F401
from app.models.natal_chart import NatalChart, NatalPlanet, NatalAspect  # noqa: F401
from app.models.daily_astrology import DailyAstrologyData  # noqa: F401
from app.models.horoscope import DailyGenericHoroscope  # noqa: F401
from app.models.forecast import DailyPersonalForecast, ForecastScore  # noqa: F401
from app.models.partner import Partner  # noqa: F401
from app.models.compatibility import CompatibilityReport, SynastryAspect  # noqa: F401
from app.models.subscription import Subscription  # noqa: F401
