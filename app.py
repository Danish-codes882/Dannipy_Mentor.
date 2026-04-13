from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from models import (
    AuthManager, LessonManager, ProgressTracker, 
    GameManager, CodeRunner, HintEngine
)
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dannipy-secret-key-2024')

# Initialize managers
auth_manager = AuthManager()
lesson_manager = LessonManager()
progress_tracker = ProgressTracker()
game_manager = GameManager()
code_runner = CodeRunner()
hint_engine = HintEngine()

# Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Context processors
@app.context_processor
def inject_globals():
    return {
        'app_name': 'DPM',
        'full_name': 'Dannipy Mentor'
    }

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        success, msg, user = auth_manager.login(email, password)
        if success:
            session['user_id'] = user.user_id
            session['username'] = user.username
            return jsonify({"success": True, "redirect": url_for('dashboard')})
        return jsonify({"success": False, "message": msg})
    
    return render_template('login.html')

@app.route('/signup', methods=['POST'])
def signup():
    email = request.form.get('email')
    password = request.form.get('password')
    username = request.form.get('username')
    
    success, msg, user = auth_manager.signup(email, password, username)
    if success:
        session['user_id'] = user.user_id
        session['username'] = user.username
        return jsonify({"success": True, "redirect": url_for('dashboard')})
    return jsonify({"success": False, "message": msg})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/forgot-password', methods=['POST'])
def forgot_password():
    email = request.form.get('email')
    token = auth_manager.generate_reset_token(email)
    if token:
        # In production, send email. Here we return token for demo.
        return jsonify({"success": True, "message": "Reset link sent to email", "token": token})
    return jsonify({"success": False, "message": "Email not found"})

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if request.method == 'POST':
        new_password = request.form.get('password')
        if auth_manager.reset_password(token, new_password):
            return jsonify({"success": True, "message": "Password reset successful"})
        return jsonify({"success": False, "message": "Invalid or expired token"})
    return render_template('reset_password.html', token=token)

@app.route('/dashboard')
@login_required
def dashboard():
    user_progress = progress_tracker.get_progress(session['user_id'])
    lessons = lesson_manager.get_all_lessons()
    total_lessons = len(lessons)
    completed_lessons = len(user_progress['completed_lessons'])
    progress_percent = (completed_lessons / total_lessons * 100) if total_lessons > 0 else 0
    
    return render_template('dashboard.html', 
                         user=session,
                         progress=user_progress,
                         lessons=lessons,
                         progress_percent=progress_percent,
                         total_lessons=total_lessons,
                         completed_lessons=completed_lessons)

@app.route('/lessons')
@login_required
def lessons():
    all_lessons = lesson_manager.get_all_lessons()
    user_progress = progress_tracker.get_progress(session['user_id'])
    completed = set(user_progress['completed_lessons'])
    return render_template('lessons.html', lessons=all_lessons, completed=completed)

@app.route('/lesson/<int:lesson_id>')
@login_required
def lesson_detail(lesson_id):
    lesson = lesson_manager.get_lesson(lesson_id)
    if not lesson:
        flash('Lesson not found')
        return redirect(url_for('lessons'))
    
    user_progress = progress_tracker.get_progress(session['user_id'])
    is_completed = lesson_id in user_progress['completed_lessons']
    
    return render_template('lesson_detail.html', 
                         lesson=lesson, 
                         is_completed=is_completed)

@app.route('/complete-lesson/<int:lesson_id>', methods=['POST'])
@login_required
def complete_lesson(lesson_id):
    progress_tracker.complete_lesson(session['user_id'], lesson_id)
    return jsonify({"success": True})

@app.route('/practice')
@login_required
def practice():
    return render_template('practice.html')

@app.route('/run-code', methods=['POST'])
@login_required
def run_code():
    code = request.json.get('code', '')
    result = code_runner.run(code)
    
    if not result['success']:
        result['hint'] = hint_engine.analyze_error(result['error'])
    
    return jsonify(result)

@app.route('/game')
@login_required
def game():
    user_progress = progress_tracker.get_progress(session['user_id'])
    levels = game_manager.get_all_levels()
    current_level = user_progress['current_level']
    completed = set(user_progress['completed_levels'])
    
    return render_template('game.html', 
                         levels=levels, 
                         current_level=current_level,
                         completed=completed,
                         total_xp=user_progress['total_xp'])

@app.route('/game/level/<int:level_id>')
@login_required
def game_level(level_id):
    user_progress = progress_tracker.get_progress(session['user_id'])
    
    if level_id > user_progress['current_level']:
        flash('Level locked. Complete previous levels first.')
        return redirect(url_for('game'))
    
    level = game_manager.get_level(level_id)
    if not level:
        return redirect(url_for('game'))
    
    return render_template('game_level.html', level=level, level_id=level_id)

@app.route('/check-solution', methods=['POST'])
@login_required
def check_solution():
    data = request.json
    level_id = data.get('level_id')
    code = data.get('code')
    
    level = game_manager.get_level(level_id)
    if not level:
        return jsonify({"error": "Level not found"})
    
    result = level.check_solution(code)
    
    if result['all_passed']:
        progress_tracker.complete_game_level(session['user_id'], level_id, level.xp_reward)
        result['xp_gained'] = level.xp_reward
    
    return jsonify(result)

@app.route('/api/progress')
@login_required
def api_progress():
    progress = progress_tracker.get_progress(session['user_id'])
    return jsonify(progress)

if __name__ == '__main__':
    app.run(debug=True, port=5000)