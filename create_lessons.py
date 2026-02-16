from app import app
from finance import db
from finance.models import Lesson

sample_lessons = [
    Lesson(title="What is Budgeting?", content="Budgeting helps you manage money wisely.", level="Beginner"),
    Lesson(title="Needs vs Wants", content="Understanding this helps you reduce overspending.", level="Beginner"),
    Lesson(title="What is Saving?", content="Saving is paying your future self.", level="Beginner"),
    Lesson(title="Emergency Fund Basics", content="Why emergency savings are important.", level="Beginner"),
    Lesson(title="Simple Investing", content="Investing helps money grow over time.", level="Beginner"),
]

with app.app_context():
    db.session.add_all(sample_lessons)
    db.session.commit()

print("Lessons added!")
