# Student Attendance System (Face Recognition)

A simple face recognition-based attendance system using Python and OpenCV (no dlib compilation needed).

## Installation

1. Install Python 3.8 or higher (if not already installed)

2. Install required libraries:
```bash
pip install opencv-python numpy pandas
```

Or install from requirements.txt:
```bash
pip install -r requirements.txt
```

## Project Structure

```
attendance_system/
 ├── faces/          # store student face images here
 ├── attendance.csv  # attendance records (auto-created)
 ├── main.py         # main program
 └── requirements.txt
```

## How to Use

### Step 1: Add Student Photos
- Put 1-2 clear photos of each student in the `faces/` folder
- Name the photo files with the student's name (e.g., `gaurav.jpg`, `rahul.jpg`)
- Supported formats: .jpg, .png, .jpeg

Example:
```
faces/
 ├── gaurav.jpg
 ├── rahul.jpg
 └── priya.png
```

### Step 2: Run the Program
```bash
python main.py
```

### Step 3: Mark Attendance
- The webcam will open and detect faces
- When a recognized face appears, it will:
  - Draw a green box around the face
  - Display the name
  - Automatically mark attendance in `attendance.csv`

### Step 4: Stop the Program
- Press `Enter` key to close the webcam and exit

## Web Dashboard

A modern web dashboard is included to view attendance records:

### Start the Web Server
```bash
python app.py
```

### View the Dashboard
Open your browser and go to: http://localhost:5000

### Dashboard Features
- Real-time attendance statistics
- Present/Absent tracking by date
- Attendance percentage for each student
- Recent activity feed
- Modern, responsive UI

## View Attendance

Attendance is saved in `attendance.csv` with columns:
- Name
- Time (when attendance was marked)

You can open this file in Excel or any text editor.

## Troubleshooting

- If camera doesn't open: Check if another application is using the webcam
- If face not recognized: Use clearer photos with good lighting and frontal face images
- If you see "No face samples found": Make sure you have added photos to the faces folder

## Requirements
- Python 3.8+
- Webcam
- Windows/Mac/Linux

## Advanced Features

### Implemented
- **Face Recognition History Timeline** - Activity feed showing attendance marks in real-time
- **Export to Excel** - Download attendance reports in Excel format
- **Attendance Percentage Calculation** - Automatic calculation per student
- **Multi-Day Tracking** - View attendance across multiple dates with date filter
- **Login System** - Secure admin access (demo: admin/1234)

### Future Enhancements
- **Cloud Integration** - This system can be scaled using cloud APIs (AWS Rekognition, Azure Face API, Google Vision AI) for better accuracy and performance
- **Deep Learning Models** - CNN-based face recognition models can be integrated for improved accuracy and robustness
- **Anti-Spoofing** - Liveness detection using blink detection, head movement analysis, or 3D face mapping
- **Auto Face Registration** - Web-based face capture for new student enrollment
- **Email Notifications** - Automated attendance reports sent to students and parents
- **Mobile App** - Cross-platform mobile application for on-the-go access
