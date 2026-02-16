import os, json
from flask import current_app
from flask_login import current_user

def get_progress():
    folder = os.path.join(current_app.instance_path, "progress")
    os.makedirs(folder, exist_ok=True)

    filepath = os.path.join(folder, f"user_{current_user.id}.json")

    if not os.path.exists(filepath):
        return {}

    with open(filepath, "r") as f:
        return json.load(f)

def save_progress(data):
    folder = os.path.join(current_app.instance_path, "progress")
    os.makedirs(folder, exist_ok=True)

    filepath = os.path.join(folder, f"user_{current_user.id}.json")

    with open(filepath, "w") as f:
        json.dump(data, f, indent=4)

def mark_screen_complete(module_id, screen_id):
    progress = get_progress()

    module_key = str(module_id)

    if module_key not in progress:
        progress[module_key] = []

    if screen_id not in progress[module_key]:
        progress[module_key].append(screen_id)

    save_progress(progress)
