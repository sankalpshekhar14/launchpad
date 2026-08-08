from importlib.metadata import PackageNotFoundError, version

from launchpad.core.capability import Capability, capability

try:
    __version__ = version("launchpad-ai")
except PackageNotFoundError:
    __version__ = "0.0.0.dev"

__all__ = ["Capability", "capability", "__version__"]
