import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - [%(levelname)s] - %(message)s'
)

# httpx/httpcore emit their own INFO-level log records for every outbound
# request, including the full request URL. Since our services pass API keys
# as URL query params (appid=, access_key=), letting those records propagate
# to the root handler configured above at DEBUG would print secrets to
# stdout. Raise their own logger levels so those records are never even
# created.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

logger = logging.getLogger('app')
logger.setLevel(logging.DEBUG)
