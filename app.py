from finance import create_app, db

app = create_app()

# Auto-create database tables
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
