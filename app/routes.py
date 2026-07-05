from functools import wraps
from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.auth_service import authenticate_user, create_user, delete_user, list_users_safe
from app.services.forecast_service import get_coverage_alerts, get_forecast_comparison, get_products

main = Blueprint("main", __name__)


@main.app_context_processor
def inject_auth_state():
    return {
        "is_authenticated": bool(session.get("is_authenticated")),
        "is_admin_authenticated": session.get("user_role") == "admin",
        "current_username": session.get("username"),
        "current_role": session.get("user_role"),
    }


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("is_authenticated"):
            return redirect(url_for("main.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get("user_role") != "admin":
            if session.get("is_authenticated"):
                return redirect(url_for("main.dashboard"))
            return redirect(url_for("main.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def _slugify(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")


def _parse_powerbi_pages(raw: str) -> list[dict[str, str]]:
    pages: list[dict[str, str]] = []
    for chunk in raw.split(";"):
        item = chunk.strip()
        if not item:
            continue
        if "|" in item:
            parts = item.split("|", 2)
            name = parts[0]
            url = parts[1] if len(parts) > 1 else ""
            page_name = parts[2] if len(parts) > 2 else ""
        else:
            name, url, page_name = item, "", ""
        name = name.strip()
        url = url.strip()
        page_name = page_name.strip()
        if not name:
            continue
        pages.append(
            {
                "key": _slugify(name),
                "name": name,
                "url": _build_powerbi_url(url, page_name),
            }
        )
    return pages


def _build_powerbi_url(url: str, page_name: str) -> str:
    if not url:
        return url
    parsed = urlsplit(url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if page_name:
        query["pageName"] = page_name
    query["chromeless"] = "1"
    query["navContentPaneEnabled"] = "false"
    query["filterPaneEnabled"] = "false"
    query["actionBarEnabled"] = "false"
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), parsed.fragment))


@main.get("/")
def home():
    if not session.get("is_authenticated"):
        return redirect(url_for("main.login"))
    return render_template("index.html")


@main.get("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    error = None
    info = None
    if session.get("is_authenticated"):
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = authenticate_user(username, password)
        if user:
            if user["role"] != "admin" and not user.get("is_verified", False):
                error = "Compte non actif. Contactez un administrateur."
                return render_template("login.html", error=error, info=info)
            session["is_authenticated"] = True
            session["username"] = user["username"]
            session["user_role"] = user["role"]
            next_url = request.args.get("next") or url_for("main.dashboard")
            return redirect(next_url)
        error = "Identifiants invalides."

    return render_template("login.html", error=error, info=info)


@main.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.login"))


@main.route("/admin", methods=["GET", "POST"])
@admin_required
def admin():
    error = None
    success = None
    admin_name = session.get("username") or ""

    if request.method == "POST":
        username = (request.form.get("new_username") or "").strip()
        email = (request.form.get("new_email") or "").strip().lower()
        password = request.form.get("new_password") or ""
        if not username or not email or not password:
            error = "Remplissez nom d'utilisateur, e-mail et mot de passe."
        elif username == admin_name:
            error = "Choisissez un autre nom d'utilisateur que le compte admin connecte."
        else:
            ok, message = create_user(
                username=username,
                email=email,
                password=password,
                role="user",
                mark_verified=True,
            )
            if ok:
                success = f"Compte utilisateur cree : {username}. L'utilisateur peut se connecter tout de suite."
            else:
                error = message

    users = list_users_safe()
    return render_template(
        "admin.html",
        error=error,
        success=success,
        users=users,
    )


@main.route("/admin/delete/<username>", methods=["POST"])
@admin_required
def admin_delete_user(username):
    admin_name = session.get("username") or ""

    if username == admin_name:
        users = list_users_safe()
        return render_template(
            "admin.html",
            error="Vous ne pouvez pas supprimer votre propre compte.",
            success=None,
            users=users,
        )

    deleted = delete_user(username)
    users = list_users_safe()

    if deleted:
        return render_template(
            "admin.html",
            error=None,
            success=f"Utilisateur « {username} » supprimé avec succès.",
            users=users,
        )
    else:
        return render_template(
            "admin.html",
            error=f"Utilisateur « {username} » introuvable.",
            success=None,
            users=users,
        )


@main.get("/powerbi")
@login_required
def powerbi():
    pages = _parse_powerbi_pages(current_app.config.get("POWERBI_PAGES", ""))
    if not pages:
        pages = [
            {
                "key": "historique",
                "name": "Historique",
                "url": current_app.config.get("POWERBI_HISTORIQUE_URL", ""),
            },
            {
                "key": "previsionnel",
                "name": "Prévisionnel",
                "url": current_app.config.get("POWERBI_PREVISIONNEL_URL", ""),
            },
        ]

    active_view = request.args.get("view", pages[0]["key"])
    active_page = next((page for page in pages if page["key"] == active_view), pages[0])

    return render_template(
        "powerbi.html",
        active_view=active_page["key"],
        active_page=active_page,
        pages=pages,
        active_url=active_page["url"],
    )


@main.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@main.get("/api/forecasts/comparison")
@login_required
def forecasts_comparison():
    produit_key_param = request.args.get("produit_key")
    year_param = request.args.get("year")
    model = request.args.get("model")

    produit_key = int(produit_key_param) if produit_key_param else None
    year = int(year_param) if year_param else None

    try:
        data = get_forecast_comparison(produit_key=produit_key, year=year, model=model)
        return jsonify({"count": len(data), "items": data})
    except Exception as exc:
        return (
            jsonify(
                {
                    "error": "Database query failed. Check SQL Server configuration.",
                    "details": str(exc),
                }
            ),
            500,
        )


@main.get("/api/products")
@login_required
def products():
    try:
        items = get_products()
        return jsonify({"count": len(items), "items": items})
    except Exception as exc:
        return (
            jsonify(
                {
                    "error": "Failed to load products.",
                    "details": str(exc),
                }
            ),
            500,
        )


@main.get("/api/alerts/coverage")
@login_required
def coverage_alerts():
    year_param = request.args.get("year")
    limit_param = request.args.get("limit")
    year = int(year_param) if year_param else None
    limit = int(limit_param) if limit_param else 10

    try:
        alerts = get_coverage_alerts(year=year, limit=limit)
        return jsonify(alerts)
    except Exception as exc:
        return (
            jsonify(
                {
                    "error": "Failed to load coverage alerts.",
                    "details": str(exc),
                }
            ),
            500,
        )