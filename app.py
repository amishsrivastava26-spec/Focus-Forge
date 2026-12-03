from flask import Flask,render_template,request,redirect,url_for,flash,session,send_file
from flask_wtf import FlaskForm
from wtforms import StringField,PasswordField,SubmitField
from wtforms.validators import DataRequired,Email
import bcrypt
import sqlite3
import matplotlib.pyplot as plt
from flask import jsonify
import threading
import session_manager
import focus_data
import focus_graphs
from database import create_table

app = Flask(__name__)
app.config['SECRET_KEY'] = 'focus-forge-study-project'
monitor_thread = None
session_status = {
    'running': False,
    'message': 'No study session is running.',
    'user_id': None,
    'refresh_dashboard': False,
    'mode': 'webcam',
    'phase': '',
    'remaining_seconds': 0
}


def get_subject_totals(user_id):
    subjects = []
    largest_total = 0
    subject_totals = focus_data.subject_wise_focus(user_id)

    for subject, focus_minutes in subject_totals.items():
        if focus_minutes and focus_minutes > largest_total:
            largest_total = focus_minutes

    for subject, focus_minutes in subject_totals.items():
        if largest_total > 0:
            bar_width = (focus_minutes / largest_total) * 100
        else:
            bar_width = 0

        subjects.append({
            'name': subject,
            'focus_minutes': round(focus_minutes or 0, 1),
            'bar_width': round(bar_width, 1)
        })

    return subjects


def run_session_in_background(subject, duration, user_id, mode, break_duration):
    global session_status

    try:
        if mode == 'pomodoro':
            session_started = session_manager.run_pomodoro_session(
                subject, duration, break_duration, user_id, session_status
            )
        else:
            session_started = session_manager.run_study_session(
                subject, duration, user_id
            )

        if session_started:
            session_status['message'] = 'Study session finished and saved.'
            session_status['refresh_dashboard'] = True
        else:
            if mode == 'pomodoro':
                session_status['message'] = 'The Pomodoro session was not saved.'
            else:
                session_status['message'] = (
                    'Could not start the webcam. Check the camera and try again.'
                )
    except Exception:
        app.logger.exception('Study session failed with an unexpected error.')
        if mode == 'pomodoro':
            print('Pomodoro timer stopped because something went wrong.')
            session_status['message'] = 'The Pomodoro timer could not finish.'
        else:
            print('Study session stopped because the webcam monitor had a problem.')
            session_status['message'] = (
                'The study session stopped because the webcam or monitor had a problem.'
            )
    finally:
        session_status['running'] = False


def init_db():
    conn = sqlite3.connect('information.db')
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()


class RegisterForm(FlaskForm):
    name = StringField("Name",validators=[DataRequired()])
    email = StringField("Email",validators=[DataRequired(),Email()])
    password = PasswordField("Password",validators=[DataRequired()])
    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    email = StringField("Email",validators=[DataRequired(),Email()])
    password = PasswordField("Password",validators=[DataRequired()])
    submit = SubmitField("Log in")


@app.route('/')
def home():
    return render_template('welcome.html')


@app.route('/register', methods=['GET','POST'])
def register():
    form = RegisterForm()

    if form.validate_on_submit():
        name = form.name.data
        email = form.email.data.strip().lower()
        password = form.password.data

        conn = sqlite3.connect('information.db')
        cur = conn.cursor()

        cur.execute("SELECT id FROM users WHERE email = ?",(email,))
        user = cur.fetchone()

        if user:
            flash("Email already registered.")
            conn.close()
            return render_template('register.html',form=form)

        hashed_password = bcrypt.hashpw(password.encode('utf-8'),bcrypt.gensalt())
        hashed_password = hashed_password.decode('utf-8')

        cur.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",(name,email,hashed_password))
        conn.commit()
        conn.close()

        flash("Registration successful. Please login.")
        return redirect(url_for('login'))

    return render_template('register.html',form=form)


@app.route('/login', methods=['GET','POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        password = form.password.data

        conn = sqlite3.connect('information.db')
        cur = conn.cursor()
        cur.execute("SELECT id,password FROM users WHERE email = ?",(email,))
        user = cur.fetchone()
        conn.close()

        if user and bcrypt.checkpw(password.encode('utf-8'),user[1].encode('utf-8')):
            session['user_id'] = user[0]
            return redirect(url_for('dashboard'))
        else:
            flash("Login failed. Check email and password.")

    return render_template('login.html',form=form)


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('information.db')
    cur = conn.cursor()
    cur.execute("SELECT id,name,email FROM users WHERE id = ?",(session['user_id'],))
    user = cur.fetchone()
    conn.close()

    if user:
        user_id = user[0]
        total_focus = focus_data.total_focus_time(user_id)
        total_duration = focus_data.total_duration(user_id)
        total_sessions = focus_data.total_sessions(user_id)
        average_focus = focus_data.avg_focus_time(user_id)
        focus_rate = focus_data.get_focus_percentage(user_id)

        subjects = get_subject_totals(user[0])

        return render_template(
            'index.html',
            user=user,
            total_focus=total_focus,
            total_duration=total_duration,
            average_focus=average_focus,
            focus_rate=focus_rate,
            average_daily_focus=focus_data.avg_daily_focus(user_id),
            average_weekly_focus=focus_data.avg_weekly_focus(user_id),
            average_monthly_focus=focus_data.avg_monthly_focus(user_id),
            average_yearly_focus=focus_data.avg_yearly_focus(user_id),
            total_sessions=total_sessions,
            forge_points=int(total_focus),
            subjects=subjects,
            first_steps_unlocked=total_sessions >= 1,
            consistent_unlocked=total_sessions >= 5,
            champion_unlocked=total_focus >= 300
        )

    session.clear()
    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


init_db()
create_table()


@app.route('/focus_graph/<graph_type>')
def focus_graph(graph_type):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    allowed_graphs = [
        'daily', 'weekly', 'monthly', 'yearly', 'subjects', 'distribution'
    ]
    if graph_type not in allowed_graphs:
        graph_type = 'weekly'

    figure = focus_graphs.make_graph(graph_type, session['user_id'])
    figure.savefig('static/focus_graph.png', format='png', bbox_inches='tight')
    plt.close(figure)
    return send_file('static/focus_graph.png', mimetype='image/png')


@app.route('/start_session', methods=['POST'])
def start_session():
    global monitor_thread, session_status

    if 'user_id' not in session:
        return jsonify({
            'success': False,
            'message': 'Please log in first.'
        }), 401

    if monitor_thread is not None and monitor_thread.is_alive():
        return jsonify({
            'success': False,
            'message': 'A session is already running.'
        })

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'success': False, 'message': 'Choose a subject and duration.'}), 400

    subject = str(data.get('subject', '')).strip()
    if subject not in [
        'Python', 'Mathematics', 'Physics', 'Digital Design',
        'Web Development', 'Other'
    ]:
        return jsonify({'success': False, 'message': 'Choose a valid subject.'}), 400

    duration_text = str(data.get('duration', ''))
    try:
        duration = float(duration_text)
    except Exception:
        return jsonify({'success': False, 'message': 'Enter a valid duration.'}), 400

    mode = data.get('mode', 'webcam')
    if mode not in ['webcam', 'pomodoro']:
        return jsonify({
            'success': False,
            'message': 'Choose a valid session mode.'
        }), 400

    if mode == 'pomodoro' and (duration < 25 or duration > 180):
        return jsonify({
            'success': False,
            'message': 'Pomodoro study time must be from 25 to 180 minutes.'
        }), 400

    if mode == 'webcam' and (duration < 1 or duration > 180):
        return jsonify({
            'success': False,
            'message': 'Choose a duration from 1 to 180 minutes.'
        }), 400

    break_duration = 0
    if mode == 'pomodoro':
        try:
            break_duration = int(data.get('break_duration', 5))
        except Exception:
            return jsonify({
                'success': False,
                'message': 'Enter a valid break time.'
            }), 400

        if break_duration < 1 or break_duration > 10:
            return jsonify({
                'success': False,
                'message': 'Break time must be from 1 to 10 minutes.'
            }), 400

    session_manager.stop_requested = False
    user_id = session['user_id']
    session_status = {
        'running': True,
        'message': 'Starting your focus session.',
        'user_id': user_id,
        'refresh_dashboard': False,
        'mode': mode,
        'phase': 'focus' if mode == 'pomodoro' else '',
        'remaining_seconds': int(duration * 60) if mode == 'pomodoro' else 0
    }

    monitor_thread = threading.Thread(
        target=run_session_in_background,
        args=(subject, duration, user_id, mode, break_duration),
        daemon=True
    )

    monitor_thread.start()

    return jsonify({
        'success': True,
        'message': 'Pomodoro timer started.' if mode == 'pomodoro'
        else 'Focus session started. Check the webcam window.'
    })


@app.route('/stop_session', methods=['POST'])
def stop_session():
    if 'user_id' not in session:
        return jsonify({
            'success': False,
            'message': 'Please log in first.'
        }), 401

    if session_status['user_id'] != session['user_id']:
        return jsonify({'success': False, 'message': 'No session is running.'}), 404

    if monitor_thread is not None and monitor_thread.is_alive():
        session_manager.stop_requested = True
        session_status['message'] = 'Stopping focus session...'

        return jsonify({
            'success': True,
            'message': 'Stopping focus session...'
        })

    return jsonify({
        'success': False,
        'message': 'No session is running.'
    })


@app.route('/session_status')
def get_session_status():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please log in first.'}), 401

    if session_status['user_id'] != session['user_id']:
        return jsonify({
            'success': True,
            'running': False,
            'message': 'No study session is running.',
            'mode': 'webcam',
            'phase': '',
            'remaining_seconds': 0,
            'refresh_dashboard': False
        })

    refresh_dashboard = session_status['refresh_dashboard']
    session_status['refresh_dashboard'] = False

    return jsonify({
        'success': True,
        'running': session_status['running'],
        'message': session_status['message'],
        'refresh_dashboard': refresh_dashboard,
        'mode': session_status['mode'],
        'phase': session_status['phase'],
        'remaining_seconds': session_status['remaining_seconds']
    })

if __name__=='__main__':
    app.run(debug=True)
