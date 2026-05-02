"""
utils/suggestions.py

Thin re-export so any module that does:
    from utils.suggestions import get_suggestions
continues to work.

The actual implementation lives in utils/resolver.py
to avoid circular imports.
"""

from utils.resolver import get_suggestions  # noqa: F401
