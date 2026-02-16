import json
import os
import csv
import io
from datetime import datetime, date, timedelta
from collections import defaultdict

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    abort,
    current_app,
    jsonify,
    send_file,
)
from flask_login import login_required, current_user

from finance import db
from finance.models import Transaction, LearnProgress


main = Blueprint("main", __name__)

# -----------------------------------
# Landing Page
# -----------------------------------
@main.route("/")
def home():
    return render_template("landing.html")


# -----------------------------------
# Dashboard
# -----------------------------------
@main.route("/dashboard")
@login_required
def dashboard():

    # -----------------------------
    # USER TRANSACTIONS
    # -----------------------------
    txns = Transaction.query.filter_by(user_id=current_user.id).all()

    total_income = sum(t.amount for t in txns if t.type == "income")
    total_expense = sum(t.amount for t in txns if t.type == "expense")
    balance = total_income - total_expense
    safe_today = round(balance / 30, 2) if balance > 0 else 0

    recent_txns = (
        Transaction.query
        .filter_by(user_id=current_user.id)
        .order_by(Transaction.date.desc())
        .limit(5)
        .all()
    )

    # -----------------------------
    # PIE CHART: EXPENSE BREAKDOWN
    # -----------------------------
    expense_breakdown = defaultdict(float)

    for t in txns:
        if t.type == "expense":
            expense_breakdown[t.category or "Other"] += t.amount

    # -----------------------------
    # WEEKLY SPENDING (LAST 7 DAYS)
    # -----------------------------
    weekly_labels = []
    weekly_values = []

    today = date.today()

    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        weekly_labels.append(day.strftime("%a"))

        daily_total = sum(
            t.amount for t in txns
            if t.type == "expense" and t.date == day
        )
        weekly_values.append(daily_total)

    # -----------------------------
    # TREND GRAPH (LAST 30 DAYS)
    # -----------------------------
    trend_labels = []
    trend_values = []

    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        trend_labels.append(day.strftime("%d %b"))

        daily_total = sum(
            t.amount for t in txns
            if t.type == "expense" and t.date == day
        )
        trend_values.append(daily_total)

    # -----------------------------
    # BUDGET PROGRESS
    # -----------------------------
    MONTHLY_BUDGET = 20000
    budget_remaining = max(MONTHLY_BUDGET - total_expense, 0)
    budget_percent = int((total_expense / MONTHLY_BUDGET) * 100) if MONTHLY_BUDGET else 0
    budget_percent = min(budget_percent, 100)

    return render_template(
        "dashboard.html",
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        safe_today=safe_today,
        recent_txns=recent_txns,
        expense_breakdown=dict(expense_breakdown),
        weekly_labels=weekly_labels,
        weekly_values=weekly_values,
        trend_labels=trend_labels,
        trend_values=trend_values,
        budget_percent=budget_percent,
        budget_remaining=budget_remaining
    )


# -----------------------------------
# Transactions Page
# -----------------------------------
@main.route("/transactions")
@login_required
def transactions():
    user_transactions = (
        Transaction.query
        .filter_by(user_id=current_user.id)
        .order_by(Transaction.date.desc())
        .all()
    )
    return render_template(
        "transactions.html",
        transactions=user_transactions
    )


# -----------------------------------
# Add Expense
# -----------------------------------
@main.route("/add-expense", methods=["POST"])
@login_required
def add_expense():
    amount = float(request.form.get("amount"))
    category = request.form.get("category")
    note = request.form.get("note")
    date_val = datetime.strptime(
        request.form.get("date"),
        "%Y-%m-%d"
    ).date()

    new_txn = Transaction(
        type="expense",
        amount=amount,
        category=category,
        note=note,
        date=date_val,
        user_id=current_user.id,
    )

    db.session.add(new_txn)
    db.session.commit()

    return redirect(url_for("main.transactions"))


# -----------------------------------
# Add Income
# -----------------------------------
@main.route("/add-income", methods=["POST"])
@login_required
def add_income():
    amount = float(request.form.get("amount"))
    note = request.form.get("note")
    date_val = datetime.strptime(
        request.form.get("date"),
        "%Y-%m-%d"
    ).date()

    new_txn = Transaction(
        type="income",
        amount=amount,
        note=note,
        date=date_val,
        user_id=current_user.id,
    )

    db.session.add(new_txn)
    db.session.commit()

    return redirect(url_for("main.transactions"))


# -----------------------------------
# Quick Add Transaction (AJAX)
# -----------------------------------
@main.route("/transactions/add", methods=["POST"])
@login_required
def add_transaction_ajax():
    data = request.get_json() or {}

    try:
        new_txn = Transaction(
            type=data.get("type"),
            amount=float(data.get("amount", 0)),
            category=data.get("category"),
            note=data.get("notes"),
            date=date.today(),
            user_id=current_user.id,
        )

        db.session.add(new_txn)
        db.session.commit()

        return jsonify(success=True)

    except Exception as e:
        current_app.logger.error("Quick Add Error", exc_info=e)
        return jsonify(success=False, error=str(e)), 400


# -----------------------------------
# Export Transactions (CSV)
# -----------------------------------
@main.route("/transactions/export")
@login_required
def export_transactions():
    txns = (
        Transaction.query
        .filter_by(user_id=current_user.id)
        .order_by(Transaction.date.desc())
        .all()
    )

    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(["date", "type", "category", "amount", "notes"])

    for t in txns:
        writer.writerow([
            t.date.isoformat(),
            t.type,
            t.category or "",
            float(t.amount),
            t.note or "",
        ])

    output = io.BytesIO()
    output.write(si.getvalue().encode("utf-8"))
    output.seek(0)

    filename = f"transactions_{date.today()}.csv"

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="text/csv",
    )


# =====================================================================
# Learn System
# =====================================================================
def load_module(module_id):
    folder = os.path.join(
        current_app.root_path,
        "static",
        "learn_modules"
    )
    file_path = os.path.join(
        folder,
        f"module{module_id}.json"
    )

    if not os.path.exists(file_path):
        return None

    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


@main.route("/learn")
@login_required
def learn():
    modules = []
    totals = {}
    progress_data = {}

    folder = os.path.join(
        current_app.root_path,
        "static",
        "learn_modules"
    )

    for filename in os.listdir(folder):
        if filename.startswith("module") and filename.endswith(".json"):
            module_id = int(
                filename.replace("module", "").replace(".json", "")
            )
            modules.append(module_id)

            data = load_module(module_id)
            totals[module_id] = len(data["screens"])

            completed = LearnProgress.query.filter_by(
                user_id=current_user.id,
                module_id=module_id,
            ).all()

            progress_data[str(module_id)] = [
                p.screen_id for p in completed
            ]

    modules.sort()

    return render_template(
        "learn.html",
        modules=modules,
        totals=totals,
        progress_data=progress_data,
    )


@main.route("/learn/module/<int:module_id>")
def module_view(module_id):
    data = load_module(module_id)

    if data is None:
        abort(404)

    return render_template(
        "module_view.html",
        module=data,
        module_id=module_id,
    )


@main.route("/learn/module/<int:module_id>/screen/<int:screen_id>")
@login_required
def screen_view(module_id, screen_id):
    data = load_module(module_id)

    if data is None:
        abort(404)

    existing = LearnProgress.query.filter_by(
        user_id=current_user.id,
        module_id=module_id,
        screen_id=screen_id,
    ).first()

    if not existing:
        db.session.add(
            LearnProgress(
                user_id=current_user.id,
                module_id=module_id,
                screen_id=screen_id,
            )
        )
        db.session.commit()

    screen = data["screens"][screen_id - 1]

    return render_template(
        "screen_view.html",
        module=data,
        module_id=module_id,
        screen=screen,
        screen_id=screen_id,
        total_screens=len(data["screens"]),
    )


# -----------------------------------
# User Profile
# -----------------------------------
@main.route("/profile")
@login_required
def profile():
    return render_template(
        "profile.html",
        user=current_user
    )
