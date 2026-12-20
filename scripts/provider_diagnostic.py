"""Read-only provider connection check; prints sanitized ProviderError only."""
from src.agent_loop import from_env
from src.embeddings import ProviderError
try:
    from_env()
    print("Provider connection ready")
except ProviderError as error:
    print(str(error))
    raise SystemExit(1)
except Exception as error:
    print("Provider setup stopped: " + type(error).__name__)
    raise SystemExit(1)
