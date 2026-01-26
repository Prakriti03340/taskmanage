from flask import Flask, request, jsonify, session
from flask_cors import CORS
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
import os
import json

app = Flask(__name__)
CORS(app, supports_credentials=True)
app.config['SECRET_KEY'] = 'work-sync-secret-key-2024'
app.secret_key = 'work-sync-secret-key-2024'

# MySQL connection details
MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'Prak2006')
MYSQL_DB = os.environ.get('MYSQL_DB', 'worksync')

def get_db():
    return pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

# Initialize database
def init_database():
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL,
                full_name VARCHAR(255),
                email VARCHAR(255),
                department VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE,
                last_login TIMESTAMP NULL
            )
        ''')
        
        # Create tasks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                deadline DATE,
                priority VARCHAR(50) DEFAULT 'Medium',
                assigned_to VARCHAR(255),
                status VARCHAR(50) DEFAULT 'Pending',
                progress INT DEFAULT 0,
                estimated_hours FLOAT DEFAULT 0,
                time_spent FLOAT DEFAULT 0,
                created_by VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')
        
        # Create work updates table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS work_updates (
                id INT AUTO_INCREMENT PRIMARY KEY,
                task_id INT,
                user_id INT,
                username VARCHAR(255),
                update_text TEXT NOT NULL,
                progress_before INT,
                progress_after INT,
                status_before VARCHAR(50),
                status_after VARCHAR(50),
                time_spent FLOAT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create activity log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS activity_log (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                username VARCHAR(255),
                action VARCHAR(255) NOT NULL,
                details TEXT,
                ip_address VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Check and create default users
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE username IN ('manager', 'employee')")
        count = cursor.fetchone()['count']
        
        if count < 2:
            # Create default manager
            cursor.execute(
                "INSERT INTO users (username, password, role, full_name, email, department) VALUES (%s, %s, %s, %s, %s, %s)",
                ('manager', generate_password_hash('admin123'), 'MANAGER', 'System Manager', 'manager@worksync.com', 'Admin')
            )
            
            # Create default employee
            cursor.execute(
                "INSERT INTO users (username, password, role, full_name, email, department) VALUES (%s, %s, %s, %s, %s, %s)",
                ('employee', generate_password_hash('user123'), 'EMPLOYEE', 'John Doe', 'employee@worksync.com', 'Development')
            )
            print("Default users created")
        
        # Check and create sample tasks
        cursor.execute("SELECT COUNT(*) as count FROM tasks")
        task_count = cursor.fetchone()['count']
        
        if task_count == 0:
            sample_tasks = [
                ('Design Landing Page', 'Create designs for marketing website', '2025-02-15', 'High', 'employee', 'Ongoing', 60, 8, 12, 'manager'),
                ('Sales Report', 'Compile Q3 sales data', '2025-02-28', 'Medium', 'employee', 'Pending', 0, 4, 0, 'manager'),
                ('Auth Service', 'Migrate to JWT standard', '2025-02-05', 'High', 'employee', 'Completed', 100, 10, 20, 'manager'),
            ]
            
            for task in sample_tasks:
                cursor.execute('''
                    INSERT INTO tasks (title, description, deadline, priority, assigned_to, status, progress, estimated_hours, time_spent, created_by)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ''', task)
            print("Sample tasks created")
        
        conn.commit()
        cursor.close()
        conn.close()
        print("Database initialized successfully")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()

# Initialize database
init_database()

# Helper function to log activity
def log_activity(user_id, username, action, details=None):
    try:
        conn = get_db()
        cursor = conn.cursor()
        ip_address = request.remote_addr if request else '127.0.0.1'
        cursor.execute('''
            INSERT INTO activity_log (user_id, username, action, details, ip_address)
            VALUES (%s, %s, %s, %s, %s)
        ''', (user_id, username, action, json.dumps(details) if details else None, ip_address))
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error logging activity: {e}")

# Login endpoint
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'success': False, 'error': 'Username and password required'}), 400
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = %s AND is_active = TRUE", (username,))
        user = cursor.fetchone()
        
        if user and check_password_hash(user['password'], password):
            # Update last login
            cursor.execute("UPDATE users SET last_login = NOW() WHERE id = %s", (user['id'],))
            conn.commit()
            
            # Log activity
            log_activity(user['id'], username, 'LOGIN')
            
            # Create session
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = user['full_name']
            
            response = jsonify({
                'success': True,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'role': user['role'],
                    'full_name': user['full_name']
                }
            })
            return response
        else:
            return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
            
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Logout endpoint
@app.route('/api/logout', methods=['POST'])
def logout():
    user_id = session.get('user_id')
    username = session.get('username')
    
    if user_id and username:
        log_activity(user_id, username, 'LOGOUT')
    
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out'})

# Check session endpoint
@app.route('/api/session', methods=['GET'])
def check_session():
    if 'user_id' in session:
        return jsonify({
            'success': True,
            'user': {
                'id': session['user_id'],
                'username': session['username'],
                'role': session['role'],
                'full_name': session['full_name']
            }
        })
    return jsonify({'success': False, 'error': 'Not authenticated'}), 401

# Get user's tasks
@app.route('/api/my-tasks', methods=['GET'])
def get_my_tasks():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    username = session['username']
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM tasks 
            WHERE assigned_to = %s 
            ORDER BY 
                CASE priority 
                    WHEN 'High' THEN 1 
                    WHEN 'Medium' THEN 2 
                    WHEN 'Low' THEN 3 
                END,
                deadline ASC
        ''', (username,))
        tasks = cursor.fetchall()
        
        return jsonify({'success': True, 'tasks': tasks})
        
    except Exception as e:
        print(f"Get tasks error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Get all tasks (for manager)
@app.route('/api/tasks', methods=['GET'])
def get_all_tasks():
    if 'user_id' not in session or session['role'] != 'MANAGER':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
        tasks = cursor.fetchall()
        
        return jsonify({'success': True, 'tasks': tasks})
        
    except Exception as e:
        print(f"Get all tasks error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Create task
@app.route('/api/tasks', methods=['POST'])
def create_task():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    data = request.json
    
    if not data.get('title') or not data.get('assigned_to'):
        return jsonify({'success': False, 'error': 'Title and assignee required'}), 400
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO tasks (title, description, deadline, priority, assigned_to, status, progress, estimated_hours, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            data['title'],
            data.get('description', ''),
            data.get('deadline'),
            data.get('priority', 'Medium'),
            data['assigned_to'],
            data.get('status', 'Pending'),
            data.get('progress', 0),
            data.get('estimated_hours', 0),
            session['username']
        ))
        
        task_id = cursor.lastrowid
        conn.commit()
        
        log_activity(session['user_id'], session['username'], 'TASK_CREATED', {
            'task_id': task_id,
            'title': data['title']
        })
        
        return jsonify({
            'success': True,
            'message': 'Task created',
            'task_id': task_id
        }), 201
        
    except Exception as e:
        print(f"Create task error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Get single task
@app.route('/api/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks WHERE id = %s', (task_id,))
        task = cursor.fetchone()
        
        if not task:
            return jsonify({'success': False, 'error': 'Task not found'}), 404
        
        if session['role'] != 'MANAGER' and task['assigned_to'] != session['username']:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        return jsonify({'success': True, 'task': task})
        
    except Exception as e:
        print(f"Get task error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Update task
@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    data = request.json
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Get current task
        cursor.execute('SELECT * FROM tasks WHERE id = %s', (task_id,))
        task = cursor.fetchone()
        
        if not task:
            return jsonify({'success': False, 'error': 'Task not found'}), 404
        
        if session['role'] != 'MANAGER' and task['assigned_to'] != session['username']:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        # Update task
        cursor.execute('''
            UPDATE tasks 
            SET title = %s, description = %s, deadline = %s, priority = %s,
                assigned_to = %s, status = %s, progress = %s, time_spent = %s,
                estimated_hours = %s, updated_at = NOW()
            WHERE id = %s
        ''', (
            data.get('title', task['title']),
            data.get('description', task['description']),
            data.get('deadline', task['deadline']),
            data.get('priority', task['priority']),
            data.get('assigned_to', task['assigned_to']),
            data.get('status', task['status']),
            data.get('progress', task['progress']),
            data.get('time_spent', task['time_spent']),
            data.get('estimated_hours', task['estimated_hours']),
            task_id
        ))
        
        conn.commit()
        
        log_activity(session['user_id'], session['username'], 'TASK_UPDATED', {
            'task_id': task_id,
            'changes': data
        })
        
        return jsonify({'success': True, 'message': 'Task updated'})
        
    except Exception as e:
        print(f"Update task error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Delete task
@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    if 'user_id' not in session or session['role'] != 'MANAGER':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT title FROM tasks WHERE id = %s', (task_id,))
        task = cursor.fetchone()
        
        if not task:
            return jsonify({'success': False, 'error': 'Task not found'}), 404
        
        cursor.execute('DELETE FROM tasks WHERE id = %s', (task_id,))
        conn.commit()
        
        log_activity(session['user_id'], session['username'], 'TASK_DELETED', {
            'task_id': task_id,
            'title': task['title']
        })
        
        return jsonify({'success': True, 'message': 'Task deleted'})
        
    except Exception as e:
        print(f"Delete task error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Submit work update
@app.route('/api/tasks/<int:task_id>/update', methods=['POST'])
def submit_work_update(task_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    data = request.json
    update_text = data.get('update_text', '').strip()
    
    if not update_text:
        return jsonify({'success': False, 'error': 'Update text required'}), 400
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Get task
        cursor.execute('SELECT * FROM tasks WHERE id = %s', (task_id,))
        task = cursor.fetchone()
        
        if not task:
            return jsonify({'success': False, 'error': 'Task not found'}), 404
        
        if task['assigned_to'] != session['username']:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        # Record update
        progress = data.get('progress', task['progress'])
        status = data.get('status', task['status'])
        time_spent = data.get('time_spent', 0)
        
        cursor.execute('''
            INSERT INTO work_updates (task_id, user_id, username, update_text, 
                                     progress_before, progress_after, 
                                     status_before, status_after, time_spent)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            task_id,
            session['user_id'],
            session['username'],
            update_text,
            task['progress'],
            progress,
            task['status'],
            status,
            time_spent
        ))
        
        # Update task
        cursor.execute('''
            UPDATE tasks 
            SET progress = %s, status = %s, time_spent = time_spent + %s, updated_at = NOW()
            WHERE id = %s
        ''', (progress, status, time_spent, task_id))
        
        conn.commit()
        
        log_activity(session['user_id'], session['username'], 'WORK_UPDATE', {
            'task_id': task_id,
            'progress': progress,
            'status': status
        })
        
        return jsonify({'success': True, 'message': 'Update submitted'})
        
    except Exception as e:
        print(f"Submit update error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

# Get dashboard stats
@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    username = session['username']
    role = session['role']
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        if role == 'MANAGER':
            cursor.execute("SELECT COUNT(*) as total FROM tasks")
            total = cursor.fetchone()['total']
            
            cursor.execute("SELECT COUNT(*) as in_progress FROM tasks WHERE status = 'Ongoing'")
            in_progress = cursor.fetchone()['in_progress']
            
            cursor.execute("SELECT COUNT(*) as completed FROM tasks WHERE status = 'Completed'")
            completed = cursor.fetchone()['completed']
            
            cursor.execute("SELECT COUNT(*) as high_priority FROM tasks WHERE priority = 'High' AND status != 'Completed'")
            high_priority = cursor.fetchone()['high_priority']
            
            cursor.execute("SELECT COUNT(DISTINCT assigned_to) as team_members FROM tasks")
            team_members = cursor.fetchone()['team_members']
            
            stats = {
                'total_tasks': total,
                'in_progress': in_progress,
                'completed': completed,
                'high_priority': high_priority,
                'team_members': team_members
            }
        else:
            cursor.execute("SELECT COUNT(*) as total FROM tasks WHERE assigned_to = %s", (username,))
            total = cursor.fetchone()['total']
            
            cursor.execute("SELECT COUNT(*) as in_progress FROM tasks WHERE assigned_to = %s AND status = 'Ongoing'", (username,))
            in_progress = cursor.fetchone()['in_progress']
            
            cursor.execute("SELECT COUNT(*) as completed FROM tasks WHERE assigned_to = %s AND status = 'Completed'", (username,))
            completed = cursor.fetchone()['completed']
            
            cursor.execute("SELECT COUNT(*) as high_priority FROM tasks WHERE assigned_to = %s AND priority = 'High' AND status != 'Completed'", (username,))
            high_priority = cursor.fetchone()['high_priority']
            
            cursor.execute("SELECT AVG(progress) as completion_rate FROM tasks WHERE assigned_to = %s", (username,))
            completion_rate = cursor.fetchone()['completion_rate'] or 0
            
            stats = {
                'total_tasks': total,
                'in_progress': in_progress,
                'completed': completed,
                'high_priority': high_priority,
                'completion_rate': round(float(completion_rate), 1)
            }
        
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'stats': stats})
        
    except Exception as e:
        print(f"Get stats error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500

# Health check
@app.route('/api/health', methods=['GET'])
def health_check():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'status': 'healthy'})
    except Exception as e:
        return jsonify({'success': False, 'status': 'unhealthy', 'error': str(e)}), 500

# Get employees list
@app.route('/api/users/employees', methods=['GET'])
def get_employees():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT username, full_name, department FROM users WHERE role = 'EMPLOYEE' AND is_active = TRUE")
        employees = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'employees': employees})
    except Exception as e:
        print(f"Get employees error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500

# Get recent updates
@app.route('/api/my-updates', methods=['GET'])
def get_my_updates():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'}), 401
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT w.*, t.title as task_title
            FROM work_updates w
            JOIN tasks t ON w.task_id = t.id
            WHERE w.user_id = %s
            ORDER BY w.created_at DESC
            LIMIT 10
        ''', (session['user_id'],))
        updates = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'updates': updates})
    except Exception as e:
        print(f"Get updates error: {e}")
        return jsonify({'success': False, 'error': 'Server error'}), 500

if __name__ == '__main__':
    print("Starting Work Sync Backend...")
    print("Database: worksync")
    print("Default users:")
    print("  Manager: manager / admin123")
    print("  Employee: employee / user123")
    app.run(debug=True, host='0.0.0.0', port=5000)       