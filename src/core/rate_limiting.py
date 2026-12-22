from slowapi import Limiter
from slowapi.util import get_remote_address

from src.core.config import settings

REDIS_URL = settings.REDIS_URL

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=REDIS_URL,
    enabled= False    # Turn it to false while testing
)
