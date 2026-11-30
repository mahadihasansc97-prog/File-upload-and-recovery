# DeepRecover AI

**AI-Powered Photo & Video Recovery, Integrity Analysis, and Media Forensics Web Application**

DeepRecover AI is a locally deployable Django web application designed to help users discover, inspect, organize, and safely export accessible photos and videos from authorized Android devices, SD cards, local folders, and ZIP backup archives.

> **Technical Transparency:** Modern Android internal storage uses file-based encryption (FBE), TRIM, and scoped storage permissions. DeepRecover AI clearly distinguishes between **accessible media discovery / backup extraction / integrity checking** and impossible software-only recovery of permanently overwritten internal storage.

---

## Local Windows Setup & Deployment

1. **Install Python 3.10+** (from [python.org](https://www.python.org/downloads/), checking *"Add Python to PATH"*).
2. **Open PowerShell in `DeepRecover-AI/`**:
   ```powershell
   cd C:\Users\mahad\OneDrive\Desktop\Recovery\DeepRecover-AI
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. **Initialize the Database**:
   ```powershell
   python manage.py makemigrations accounts devices scanner media_analyzer ai_engine duplicate_detector recovery reports
   python manage.py migrate
   python manage.py createsuperuser
   ```
4. **Run Automated Tests**:
   ```powershell
   python manage.py test tests
   ```
5. **Start the Development Server**:
   ```powershell
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.

---

## Optional External Tools

- **FFmpeg / FFprobe**: Add `ffmpeg` and `ffprobe` to your system `PATH` for deep container/codec inspection in the Video Recovery Center and Integrity Checker (OpenCV fallback is built-in if FFmpeg is not installed).
- **Android Platform Tools (`adb`)**: Add `adb` to `PATH` and enable **USB Debugging** on your Android device to detect authorized devices and import accessible media folders (`/sdcard/DCIM`, `/sdcard/Pictures`, `/sdcard/Movies`, `/sdcard/Download`).

---

## MySQL Migration (Optional)

Update `.env`:
```env
DB_ENGINE=mysql
MYSQL_DATABASE=deeprecover_ai
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
```
Install `mysqlclient` (or `pymysql`) and run `python manage.py migrate`.
