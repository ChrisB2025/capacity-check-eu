"""Who may open the Job Guarantee section.

``JG_ACCESS`` is ``off`` (default: the section does not exist), ``staff``
(staff accounts only) or ``login`` (anyone signed in, including MML EU
members handed over by /sso/). The section checks this itself, because in
public read-only mode the site's login middleware lets every path through.
"""

from __future__ import annotations

from functools import wraps

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.http import Http404

MODES = ("off", "staff", "login")


def mode() -> str:
    m = (getattr(settings, "JG_ACCESS", "off") or "off").lower()
    return m if m in MODES else "off"


def can_view(user) -> bool:
    m = mode()
    if m == "off" or not user.is_authenticated:
        return False
    return user.is_staff if m == "staff" else True


def jg_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if mode() == "off":
            raise Http404
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not can_view(request.user):
            raise Http404
        return view(request, *args, **kwargs)

    return wrapped


def context(request):
    from engine.jg import text

    return {"JG_VISIBLE": can_view(request.user), "JG_NOT_CLAIMED": text.not_claimed()}
