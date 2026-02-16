from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, current_user
from finance import db
from finance.models import Goal

goals = Blueprint("goals", __name__)

# LOAD GOALS
@goals.route("/goals")
@login_required
def goals_page():
    user_goals = Goal.query.filter_by(user_id=current_user.id).all()
    return render_template("goals.html", goals=user_goals)


# ADD GOAL
@goals.route("/add-goal", methods=["POST"])
@login_required
def add_goal():
    title = request.form.get("title")
    target_amount = float(request.form.get("target_amount"))

    new_goal = Goal(
        title=title,
        target_amount=target_amount,
        user_id=current_user.id
    )

    db.session.add(new_goal)
    db.session.commit()

    return redirect(url_for("goals.goals_page"))


# UPDATE SAVED AMOUNT
@goals.route("/update-goal/<int:goal_id>", methods=["POST"])
@login_required
def update_goal(goal_id):
    add_amount = float(request.form.get("add_amount"))

    goal = Goal.query.get_or_404(goal_id)

    # Ensure user owns the goal
    if goal.user_id != current_user.id:
        return "Unauthorized", 403

    goal.saved_amount += add_amount
    db.session.commit()

    return redirect(url_for("goals.goals_page"))
