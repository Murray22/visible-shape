"""Import the visible_shape package before any test module puts scripts/ on sys.path: scripts/visible_shape.py (the
driver) shares the package's name and would otherwise shadow it."""
import visible_shape  # noqa: F401
