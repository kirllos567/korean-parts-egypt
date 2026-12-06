import hashlib
import hmac
import secrets
from functools import wraps

from flask import abort, current_app, g, redirect, request, session, url_for


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf():
    sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token") or ""
    if not session.get("csrf") or not hmac.compare_digest(sent.encode(), session["csrf"].encode()):
        abort(400)


def rate_limit(bucket, limit, seconds, identity=None):
    """Database-backed so the limit holds across worker processes."""
    if not current_app.config.get("RATE_LIMITS", True):
        return
    key = f"{bucket}:{identity or request.remote_addr}"
    db = current_app.db
    db.execute("DELETE FROM rate_limits WHERE at < now() - interval '1 day'")
    count = db.val("SELECT count(*) FROM rate_limits WHERE key=$1 AND at > now() - make_interval(secs => $2)", key, seconds)
    if count >= limit:
        abort(429)
    db.execute("INSERT INTO rate_limits (key) VALUES ($1)", key)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(user):
    csrf = session.get("csrf")
    keep = {k: session[k] for k in ("cart", "currency") if k in session}
    session.clear()
    session.update(keep)
    session["csrf"] = secrets.token_urlsafe(32) if csrf else secrets.token_urlsafe(32)
    session["uid"], session["sv"] = user["id"], user["session_version"]
    session.permanent = True


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            return redirect(url_for("account.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def has_permission(user, permission):
    perms = (user or {}).get("permissions") or []
    return "*" in perms or permission in perms


def requires(permission):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not g.user:
                return redirect(url_for("account.login", next=request.path))
            if not has_permission(g.user, permission):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def audit(action, entity=None, entity_id=None, **details):
    current_app.db.insert("audit_logs", {
        "user_id": g.user["id"] if g.get("user") else None, "action": action, "entity": entity,
        "entity_id": None if entity_id is None else str(entity_id), "details": details, "ip": request.remote_addr})


def safe_next(target, fallback):
    """Only same-site relative paths, to avoid open redirects."""
    # Browsers drop tabs and newlines inside URLs, so "/<tab>/host" would leave the site.
    if (target and target.startswith("/") and not target.startswith("//") and "\\" not in target
            and not any(ord(c) < 32 or ord(c) == 127 for c in target)):
        return target
    return fallback
