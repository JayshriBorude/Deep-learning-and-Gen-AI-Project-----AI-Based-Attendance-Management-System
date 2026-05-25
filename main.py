import cv2
import os
import numpy as np
import pandas as pd
from datetime import datetime

# Load Haar Cascade classifier for face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Load images and train a simple recognizer
path = 'faces'
images = []
classNames = []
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
            images.append(img)
            classNames.append(os.path.splitext(file)[0])

# Train LBPH face recognizer
recognizer = cv2.face.LBPHFaceRecognizer_create()
if len(face_samples) > 0:
    labels_int = [i for i in range(len(labels))]
    recognizer.train(face_samples, np.array(labels_int))
else:
    print("No face samples found. Please add photos to the faces folder.")
    exit()

# Mark attendance
def markAttendance(name):
    file = 'attendance.csv'
    if not os.path.exists(file):
        with open(file, 'w') as f:
            f.write('Name,Date,Time\n')

    df = pd.read_csv(file)
    now = datetime.now()
    date = now.strftime('%Y-%m-%d')
    timeString = now.strftime('%H:%M:%S')
    
    # Handle old format (Name,Time) vs new format (Name,Date,Time)
    if 'Date' not in df.columns:
        # Old format - convert to new format
        df['Date'] = pd.to_datetime(df['Time'], format='%H:%M:%S').apply(lambda x: x.date())
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')
        # Save with new format
        df.to_csv(file, index=False)
    
    # Check if already marked today
    today_records = df[df['Date'] == date]
    if name in today_records['Name'].values:
        print(f"⚠️ {name} already marked attendance today at {timeString}")
        return "already_marked"
    
    # Check if name exists in records (for duplicate prevention same day)
    if name not in df['Name'].values or (df[df['Name'] == name]['Date'].values[0] != date if name in df['Name'].values else True):
        with open(file, 'a') as f:
            f.write(f'{name},{date},{timeString}\n')
        print(f"✅ Attendance marked for {name} at {timeString}")
        return "marked"
    
    print(f"⚠️ {name} already marked attendance today")
    return "already_marked"

# Start webcam - robust initialization
print("Press ENTER to exit")
print("Starting camera...")

# Try different camera backends
backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
cap = None

for backend in backends:
    try:
        cap = cv2.VideoCapture(0, backend)
        if cap.isOpened():
            # Test reading a frame
            success, test_frame = cap.read()
            if success:
                print(f"Camera opened successfully with backend: {backend}")
                break
            else:
                cap.release()
                cap = None
        else:
            cap = None
    except:
        cap = None
        continue

if cap is None or not cap.isOpened():
    print("Error: Could not open camera. Trying different indices...")
    # Try different camera indices
    for i in range(3):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            success, test_frame = cap.read()
            if success:
                print(f"Camera opened at index {i}")
                break
            else:
                cap.release()
                cap = None
        else:
            cap = None

if cap is None or not cap.isOpened():
    print("Error: Could not open any camera. Please check:")
    print("  1. Camera is not being used by another application")
    print("  2. Camera is properly connected")
    print("  3. Camera permissions are granted")
    exit()

# Set camera properties for better performance
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)

print("Camera initialized successfully")

while True:
    success, img = cap.read()
    if not success:
        print("Failed to read from camera, retrying...")
        cap.release()
        time.sleep(1)
        # Reinitialize camera
        for backend in backends:
            try:
                cap = cv2.VideoCapture(0, backend)
                if cap.isOpened():
                    success, test_frame = cap.read()
                    if success:
                        print("Camera reconnected")
                        break
                    else:
                        cap.release()
                        cap = None
            except:
                cap = None
                continue
        
        if cap is None or not cap.isOpened():
            print("Camera reconnection failed")
            break
        continue
    
    # Convert to grayscale for detection
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Detect faces - more sensitive parameters
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(30, 30))
    
    for (x, y, w, h) in faces:
        face_gray = gray[y:y+h, x:x+w]
        
        # Recognize the face
        label, confidence = recognizer.predict(face_gray)
        
        if confidence < 70:
            name = classNames[label].upper()
            status = markAttendance(name)
            
            if status == "marked":
                cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(img, f"{name} - MARKED", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            elif status == "already_marked":
                cv2.rectangle(img, (x, y), (x+w, y+h), (255, 255, 0), 2)
                cv2.putText(img, f"{name} - ALREADY", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        else:
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 0, 255), 2)
            cv2.putText(img, "UNKNOWN", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

    cv2.imshow('Webcam', img)
    if cv2.waitKey(1) == 13:  # ENTER key
        break

cap.release()
cv2.destroyAllWindows()
