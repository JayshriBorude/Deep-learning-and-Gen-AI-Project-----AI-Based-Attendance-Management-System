from flask import Flask, render_template, jsonify, request, session, redirect, url_for, send_file, send_from_directory
import pandas as pd
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'attendance-system-secret-key-2026'

# Fake login credentials
LOGIN_USERNAME = "admin"
LOGIN_PASSWORD = "1234"

def get_attendance_data():
    if not os.path.exists('attendance.csv'):
        return []
    
    df = pd.read_csv('attendance.csv')
    
    # Handle old format (Name,Time) vs new format (Name,Date,Time)
    if 'Date' not in df.columns:
        df['Date'] = pd.to_datetime(df['Time'], format='%H:%M:%S').apply(lambda x: x.date())
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')
    
    # Group by date and name
    records = []
    for date in df['Date'].unique():
        date_df = df[df['Date'] == date]
        for name in date_df['Name'].unique():
            time_str = date_df[date_df['Name'] == name]['Time'].values[0]
            records.append({
                'name': name,
                'date': date,
                'time': time_str,
                'status': 'Present'
            })
    
    return records

def get_all_dates():
    if not os.path.exists('attendance.csv'):
        return []
    
    df = pd.read_csv('attendance.csv')
    
    # Handle old format vs new format
    if 'Date' not in df.columns:
        df['Date'] = pd.to_datetime(df['Time'], format='%H:%M:%S').apply(lambda x: x.date())
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')
    
    return sorted(df['Date'].unique(), reverse=True)

def get_student_names():
    if not os.path.exists('faces'):
        return []
    
    names = []
    for file in os.listdir('faces'):
        if file.endswith(('.jpg', '.jpeg', '.png')) and file != 'README.txt':
            names.append(os.path.splitext(file)[0])
    
    return sorted(names)

@app.route('/static/faces/<filename>')
def serve_face(filename):
    return send_from_directory('faces', filename)

@app.route('/')
def index():
    # Redirect to login if not logged in
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    # Protect dashboard - require login
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    # If already logged in, redirect to dashboard
    if session.get('logged_in'):
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    from flask import request
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if username == LOGIN_USERNAME and password == LOGIN_PASSWORD:
        session['logged_in'] = True
        session['username'] = username
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Invalid credentials'})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/detention')
def detention():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('detention.html')

@app.route('/students')
def students():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('students.html')

@app.route('/export_excel')
def export_excel():
    if not os.path.exists('attendance.csv'):
        return "No attendance data", 404
    
    df = pd.read_csv('attendance.csv')
    excel_file = 'attendance_export.xlsx'
    df.to_excel(excel_file, index=False)
    return send_file(excel_file, as_attachment=True, download_name='attendance_report.xlsx')

@app.route('/api/students')
def api_students():
    import cv2
    from datetime import datetime
    
    path = 'faces'
    students = []
    
    if os.path.exists(path):
        for file in os.listdir(path):
            if file.endswith(('.jpg', '.jpeg', '.png')):
                name = os.path.splitext(file)[0]
                file_path = os.path.join(path, file)
                mod_time = os.path.getmtime(file_path)
                students.append({
                    'name': name,
                    'image': file,
                    'mod_time': mod_time
                })
    
    # Sort by modification time (newest first)
    students.sort(key=lambda x: x['mod_time'], reverse=True)
    
    # Get last retrained time from trainer.yml modification time
    last_retrained = None
    if os.path.exists('trainer.yml'):
        mod_time = os.path.getmtime('trainer.yml')
        last_retrained = datetime.fromtimestamp(mod_time).strftime('%Y-%m-%d %H:%M:%S')
    
    return jsonify({
        'students': students,
        'last_retrained': last_retrained
    })

@app.route('/api/retrain', methods=['POST'])
def api_retrain():
    import cv2
    import numpy as np
    from datetime import datetime
    
    try:
        # Load Haar Cascade classifier for face detection
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # Load images and train
        path = 'faces'
        face_samples = []
        labels = []
        
        for file in os.listdir(path):
            if file.endswith(('.jpg', '.jpeg', '.png')):
                img = cv2.imread(f'{path}/{file}')
                if img is not None:
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    faces = face_cascade.detectMultiScale(gray, 1.3, 5)
                    for (x, y, w, h) in faces:
                        face_samples.append(gray[y:y+h, x:x+w])
                        labels.append(os.path.splitext(file)[0])
        
        # Train LBPH face recognizer
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        if len(face_samples) > 0:
            labels_int = [i for i in range(len(labels))]
            recognizer.train(face_samples, np.array(labels_int))
            recognizer.save('trainer.yml')
            return jsonify({'success': True, 'message': f'Model retrained with {len(face_samples)} face samples'})
        else:
            return jsonify({'success': False, 'message': 'No face samples found'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/detention')
def api_detention():
    records = get_attendance_data()
    dates = get_all_dates()
    students = get_student_names()
    
    detention_list = []
    
    for student in students:
        # Calculate attendance percentage
        present_days = sum(1 for r in records if r['name'].lower() == student.lower())
        total_days = len(dates)
        percentage = (present_days / total_days * 100) if total_days > 0 else 0
        
        detention_list.append({
            'name': student,
            'present_days': present_days,
            'total_days': total_days,
            'percentage': round(percentage, 2),
            'is_detained': percentage < 75
        })
    
    return jsonify({
        'detention_list': detention_list
    })

@app.route('/export_detention_pdf')
def export_detention_pdf():
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font
    from openpyxl.utils import get_column_letter
    import io
    
    records = get_attendance_data()
    dates = get_all_dates()
    students = get_student_names()
    
    # Create Excel workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Detention List"
    
    # Add headers
    headers = ['Name', 'Present Days', 'Total Days', 'Attendance %', 'Detained']
    ws.append(headers)
    
    # Style headers
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    
    # Add data and format detained rows
    red_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    red_font = Font(color="DC2626", bold=True)
    
    for idx, student in enumerate(students, start=2):
        present_days = sum(1 for r in records if r['name'].lower() == student.lower())
        total_days = len(dates)
        percentage = (present_days / total_days * 100) if total_days > 0 else 0
        is_detained = percentage < 75
        
        ws.append([student, present_days, total_days, f"{percentage:.2f}%", 'YES' if is_detained else 'NO'])
        
        # Apply red formatting if detained
        if is_detained:
            for col in range(1, 6):
                cell = ws.cell(row=idx, column=col)
                cell.fill = red_fill
                cell.font = red_font
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 20)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Save to bytes
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        as_attachment=True,
        download_name='detention_list.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@app.route('/api/attendance')
def api_attendance():
    from flask import request
    date_filter = request.args.get('date', 'all')
    
    all_records = get_attendance_data()
    dates = get_all_dates()
    students = get_student_names()
    
    # Filter records by date if specified
    if date_filter != 'all':
        records = [r for r in all_records if r['date'] == date_filter]
    else:
        records = all_records
    
    # Create attendance matrix
    attendance_matrix = []
    for student in students:
        student_data = {'name': student, 'attendance': {}}
        
        # If filtering by specific date, only check that date
        if date_filter != 'all':
            student_data['attendance'][date_filter] = any(
                r['name'].lower() == student.lower() and r['date'] == date_filter for r in all_records
            )
        else:
            # Check all dates for full matrix
            for date in dates:
                is_present = any(r['name'].lower() == student.lower() and r['date'] == date for r in all_records)
                student_data['attendance'][date] = is_present
        
        attendance_matrix.append(student_data)
    
    return jsonify({
        'records': records,
        'dates': dates,
        'matrix': attendance_matrix,
        'filtered_date': date_filter
    })

@app.route('/api/stats')
def api_stats():
    records = get_attendance_data()
    dates = get_all_dates()
    students = get_student_names()
    
    # Real-time stats for today
    today = datetime.now().strftime('%Y-%m-%d')
    total_students = len(students)
    present_today = len([r for r in records if r['date'] == today])
    absent_today = total_students - present_today
    
    # Historical stats
    total_days = len(dates)
    stats = []
    
    for student in students:
        present_days = sum(1 for r in records if r['name'].lower() == student.lower())
        absent_days = total_days - present_days
        percentage = (present_days / total_days * 100) if total_days > 0 else 0
        
        stats.append({
            'name': student,
            'present': present_days,
            'absent': absent_days,
            'percentage': round(percentage, 1)
        })
    
    return jsonify({
        'today': {
            'total_students': total_students,
            'present_today': present_today,
            'absent_today': absent_today,
            'date': today
        },
        'student_stats': stats
    })

@app.route('/api/live-status')
def api_live_status():
    # Check if detection is running (based on recent attendance)
    records = get_attendance_data()
    today = datetime.now().strftime('%Y-%m-%d')
    recent_records = [r for r in records if r['date'] == today]
    
    # Get last detection time
    if recent_records:
        last_time = recent_records[-1]['time']
        return jsonify({
            'status': 'active',
            'last_detection': last_time,
            'count_today': len(recent_records)
        })
    else:
        return jsonify({
            'status': 'inactive',
            'last_detection': None,
            'count_today': 0
        })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
