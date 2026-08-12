import logging
try:
    from pythonjsonlogger import jsonlogger
except Exception:
    jsonlogger = None


def configure_logging(service_name: str = "billing-api", level: int = logging.INFO):
    """Configure structured JSON logging for the application.

    If python-json-logger is not installed, falls back to basic logging.
    Adds a filter that injects correlation_id if available through a contextual getter.
    """
    logger = logging.getLogger()

    # Remove default handlers and set our own
    for h in list(logger.handlers):
        logger.removeHandler(h)

    handler = logging.StreamHandler()

    if jsonlogger:
        fmt_fields = [
            'asctime', 'levelname', 'name', 'message',
            'correlation_id', 'trace_id', 'span_id', 'service'
        ]
        formatter = jsonlogger.JsonFormatter(fmt='%(asctime)s %(levelname)s %(name)s %(message)s')
        handler.setFormatter(formatter)
    else:
        # fallback human readable
        formatter = logging.Formatter('%(asctime)s %(levelname)s %(name)s %(message)s')
        handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.setLevel(level)

    # Add a filter to inject correlation_id from middleware context if available
    try:
        from .middleware_correlation import get_correlation_id

        class CorrelationFilter(logging.Filter):
            def filter(self, record):
                try:
                    record.correlation_id = get_correlation_id() or ''
                except Exception:
                    record.correlation_id = ''
                # placeholder fields for trace/span if present
                record.trace_id = getattr(record, 'trace_id', '')
                record.span_id = getattr(record, 'span_id', '')
                record.service = service_name
                return True

        logger.addFilter(CorrelationFilter())
    except Exception:
        # If middleware not available yet, skip silently — filter is optional
        pass

    return logger
