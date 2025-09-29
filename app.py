import json
import os
from werkzeug.utils import secure_filename
# Flask pop up windows for log in option
from flask import Flask, render_template, request, redirect, url_for, flash
import uuid
from calendar import monthrange
from datetime import datetime, date
import random

app = Flask(__name__)
app.secret_key = 'your_secret_key'

DATA_FILE = 'dog_profile.json'
CALENDAR_FILE = 'calendar_events.json'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
# Dog care tips
DOG_TIPS = [
    "🐾 Brush your dog regularly to reduce shedding and keep their coat healthy.",
    "💧 Always provide fresh water—hydration is key to good health.",
    "🦴 Avoid cooked bones—they can splinter and cause injury.",
    "🛁 Bathe your dog only when needed to preserve natural oils.",
    "🎾 Daily playtime helps reduce anxiety and builds trust.",
    "🧼 Clean your dog’s food and water bowls weekly to prevent bacteria.",
    "🐶 Check your dog’s ears for wax buildup or signs of infection.",
    "🦷 Dental chews and brushing help prevent gum disease.",
    "🚶‍♀️ Regular walks support digestion and joint health.",
    "🍎 Try adding small bits of apple or carrot for a crunchy treat!"
]

# 🐶 Dog Profile Routes

@app.route('/', methods=['GET', 'POST'])
def home():
    try:
        with open(DATA_FILE, 'r') as f:
            content = f.read().strip()
            dog_data = json.loads(content) if content else None
    except FileNotFoundError:
        dog_data = None

    age = None
    if dog_data and 'birthdate' in dog_data:
        age = calculate_age(dog_data['birthdate'])

    if request.method == 'POST':
        dog_data = {
            'name': request.form.get('name'),
            'birthdate': request.form.get('birthdate'),
            'breed': request.form.get('breed'),
            'weight': request.form.get('weight'),
            'food': request.form.get('food'),
            'vet': request.form.get('vet'),
            'photo': None
        }

        photo = request.files.get('photo')
        if photo and allowed_file(photo.filename):
            filename = secure_filename(photo.filename)
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            photo.save(photo_path)
            dog_data['photo'] = filename

        with open(DATA_FILE, 'w') as f:
            json.dump(dog_data, f, indent=2)

        flash("You are logged in!") 
        return redirect(url_for('home'))
# Display upcoming events
    try:
        with open(CALENDAR_FILE, 'r') as f:
            data = json.load(f)
            all_events = data.get('events', [])
    except (FileNotFoundError, json.JSONDecodeError):
        all_events = []
# Filter and sort upcoming events
    today = date.today()
    upcoming_events = [
        e for e in all_events
        if datetime.strptime(e['date'], "%Y-%m-%d").date() >= today
    ]
    upcoming_events.sort(key=lambda e: datetime.strptime(e['date'], "%Y-%m-%d"))
# Limit to next five events
    tip_of_the_day = random.choice(DOG_TIPS)

    return render_template('dog_app.html', dog=dog_data, age=age, tip=tip_of_the_day, events=upcoming_events)
# View and Edit Profile
@app.route('/view')
def view_profile():
    try:
        with open(DATA_FILE, 'r') as f:
            content = f.read().strip()
            dog_data = json.loads(content) if content else None
    except FileNotFoundError:
        dog_data = None

    age = None
    if dog_data and 'birthdate' in dog_data:
        age = calculate_age(dog_data['birthdate'])

    return render_template('view_profile.html', dog=dog_data, age=age)

# Edit Profile
@app.route('/edit', methods=['GET', 'POST'])
def edit_profile():
    try:
        with open(DATA_FILE, 'r') as f:
            content = f.read().strip()
            dog_data = json.loads(content) if content else None
    except FileNotFoundError:
        dog_data = None

    if request.method == 'POST':
        dog_data = {
            'name': request.form.get('name'),
            'birthdate': request.form.get('birthdate'),
            'breed': request.form.get('breed'),
            'weight': request.form.get('weight'),
            'food': request.form.get('food'),
            'vet': request.form.get('vet'),
            'photo': dog_data.get('photo')  # Keep existing photo
        }

        with open(DATA_FILE, 'w') as f:
            json.dump(dog_data, f, indent=2)

        flash("Profile updated!")
        return redirect(url_for('view_profile'))

    return render_template('edit_profile.html', dog=dog_data)

# Update Photo
@app.route('/update-photo', methods=['POST'])
def update_photo():
    if 'new_photo' not in request.files:
        flash('No file part')
        return redirect(url_for('home'))

    file = request.files['new_photo']
    if file.filename == '':
        flash('No selected file')
        return redirect(url_for('home'))

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        try:
            with open(DATA_FILE, 'r') as f:
                dog_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            dog_data = {}

        dog_data['photo'] = filename
        with open(DATA_FILE, 'w') as f:
            json.dump(dog_data, f, indent=2)

        flash('Photo updated successfully!')
    else:
        flash('Invalid file type.')
    return redirect(url_for('home'))

# Logout
@app.route('/logout')
def logout():
    try:
        os.remove(DATA_FILE)
    except FileNotFoundError:
        pass
    flash("You have been logged out.")
    return redirect(url_for('home'))

# 📅 Calendar Routes
@app.route('/calendar', methods=['GET', 'POST'])
def calendar():
    try:
        with open(CALENDAR_FILE, 'r') as f:
            data = json.load(f)
            events = data.get('events', [])
    except (FileNotFoundError, json.JSONDecodeError):
        events = []

    if request.method == 'POST':
        new_event = {
            'id': str(uuid.uuid4()),
            'date': request.form.get('date'),
            'type': request.form.get('type'),
            'notes': request.form.get('notes')
        }

        events.append(new_event)
        with open(CALENDAR_FILE, 'w') as f:
            json.dump({'events': events}, f, indent=2)
        flash("Event added to calendar!")

        return redirect(url_for('calendar'))

    filter_type = request.args.get('type')
    if filter_type:
        events = [e for e in events if e['type'].lower() == filter_type.lower()]

    events.sort(key=lambda e: datetime.strptime(e['date'], '%Y-%m-%d'))
    current_date = date.today().isoformat()
    return render_template('calendar.html', events=events, filter_type=filter_type, current_date=current_date)

# Edit and delete events
@app.route('/edit_event/<event_id>', methods=['GET', 'POST'])
def edit_event(event_id):
    try:
        with open(CALENDAR_FILE, 'r') as f:
            data = json.load(f)
            events = data.get('events', [])
    except (FileNotFoundError, json.JSONDecodeError):
        events = []

# Find event by ID
    event = next((e for e in events if e['id'] == event_id), None)

    if not event:
        flash("Event not found.")
        return redirect(url_for('calendar'))
# Handle for submission
    if request.method == 'POST':

        event['date'] = request.form.get('date')
        event['type'] = request.form.get('type')
        event['notes'] = request.form.get('notes')
# Save updates
        with open(CALENDAR_FILE, 'w') as f:
            json.dump({'events': events}, f, indent=2)

        flash("Event updated!")
        return redirect(url_for('calendar'))

    return render_template('edit_event.html', event=event)

# Delete event
@app.route('/delete_event/<event_id>', methods=['POST'])
def delete_event(event_id):
    try:
        with open(CALENDAR_FILE, 'r') as f:
            data = json.load(f)
            events = data.get('events', [])
    except (FileNotFoundError, json.JSONDecodeError):
        events = []

    events = [e for e in events if e['id'] != event_id]

    with open(CALENDAR_FILE, 'w') as f:
        json.dump({'events': events}, f, indent=2)

    flash("Event deleted.")
    return redirect(url_for('calendar'))

# Calendar grid view
@app.route('/calendar_grid')
def calendar_grid():
    year = int(request.args.get('year', date.today().year))
    month = int(request.args.get('month', date.today().month))
    current_day = date.today().day if year == date.today().year and month == date.today().month else None

    try:
        with open(CALENDAR_FILE, 'r') as f:
            data = json.load(f)
            events = data.get('events', [])
    except (FileNotFoundError, json.JSONDecodeError):
        events = []
# Filter events for the month
    month_events = [e for e in events if datetime.strptime(e['date'], '%Y-%m-%d').month == month and
                    datetime.strptime(e['date'], '%Y-%m-%d').year == year]

    first_day, num_days = monthrange(year, month)
    calendar_days = [[] for _ in range(first_day)] + [[] for _ in range(num_days)]
# Pad to ensure five weeks
    while len(calendar_days) < 35:
        calendar_days.append([])
# Normalize event types and place in calendar
    for event in month_events:
        day = datetime.strptime(event['date'], '%Y-%m-%d').day
        event['normalized_type'] = normalize_type(event['type'])
        calendar_days[day - 1 + first_day].append(event)

    return render_template('calendar_grid.html',
                           calendar_days=calendar_days,
                           month=month,
                           year=year,
                           current_day=current_day,
                           first_day=first_day,
                           num_days=num_days)
# Helper functions
def normalize_type(event_type):
    type_map = {
        'vet': 'vet',
        'vet checkup': 'vet',
        'vaccination': 'vaccination',
        'grooming': 'grooming'
    }
    return type_map.get(event_type.lower(), 'other')

# File upload validation
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Age calculation
def calculate_age(birthdate_str):
    birthdate = datetime.strptime(birthdate_str, "%Y-%m-%d").date()
    today = date.today()
    return today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))

# Service worker route
@app.route('/service-worker.js')
def sw():
    return app.send_static_file('service-worker.js')

# Run the app in debug mode
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

# Run the app
if __name__ == '__main__':
        app.run(debug=True)
