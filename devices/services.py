import logging
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

# Only user-accessible Android shared media directories are ever queried.
SAFE_ANDROID_MEDIA_FOLDERS = [
    '/sdcard/DCIM',
    '/sdcard/Pictures',
    '/sdcard/Movies',
    '/sdcard/Download',
    '/sdcard/WhatsApp/Media',
]


def mask_serial(serial: str) -> str:
    """Mask device serial so full hardware IDs are not exposed in logs or DB."""
    if len(serial) <= 4:
        return '****'
    return f"{'*' * (len(serial) - 4)}{serial[-4:]}"


def is_adb_available() -> bool:
    """Return True if the `adb` binary is available on PATH."""
    return shutil.which('adb') is not None


def _run_adb(args: list[str], timeout: int = 10) -> tuple[bool, str]:
    """Execute an ADB command safely with a strict timeout."""
    if not is_adb_available():
        return False, 'ADB (Android Debug Bridge) is not installed or not in PATH.'
    try:
        result = subprocess.run(
            ['adb', *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode != 0:
            return False, (result.stderr or result.stdout or 'ADB command failed').strip()
        return True, result.stdout.strip()
    except subprocess.TimeoutExpired:
        return False, 'ADB command timed out.'
    except OSError as exc:
        logger.warning('ADB execution error: %s', exc)
        return False, 'Unable to run ADB on this host.'


def detect_adb_devices() -> dict:
    """
    Detect USB-connected Android devices via ADB.
    Never attempts to bypass USB debugging authorization.
    """
    if not is_adb_available():
        return {
            'adb_installed': False,
            'devices': [],
            'message': 'ADB is not installed on this system. You can still use Manual Upload or SD Card Folder Scan.',
        }

    ok, output = _run_adb(['devices', '-l'])
    if not ok:
        return {'adb_installed': True, 'devices': [], 'message': output}

    devices = []
    for line in output.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        model = 'Android Device'
        for token in parts[2:]:
            if token.startswith('model:'):
                model = token.split(':', 1)[1].replace('_', ' ')

        authorized = state == 'device'
        android_version = ''
        folders = []
        if authorized:
            v_ok, v_out = _run_adb(['-s', serial, 'shell', 'getprop', 'ro.build.version.release'])
            if v_ok:
                android_version = v_out.strip()
            folders = list_accessible_android_folders(serial)

        devices.append({
            'serial': serial,
            'serial_masked': mask_serial(serial),
            'state': state,
            'authorized': authorized,
            'model': model,
            'android_version': android_version,
            'accessible_folders': folders,
        })

    return {
        'adb_installed': True,
        'devices': devices,
        'message': 'Device scan complete.' if devices else 'No USB Android devices detected.',
    }


def list_accessible_android_folders(serial: str) -> list[str]:
    """Check which standard shared media folders exist and are readable."""
    accessible = []
    for folder in SAFE_ANDROID_MEDIA_FOLDERS:
        ok, _ = _run_adb(['-s', serial, 'shell', 'ls', '-d', folder], timeout=5)
        if ok:
            accessible.append(folder)
    return accessible


def pull_authorized_folder(serial: str, remote_folder: str, local_dest: Path) -> tuple[bool, str]:
    """
    Pull files from an explicitly allowed Android media folder into a local directory.
    """
    if remote_folder not in SAFE_ANDROID_MEDIA_FOLDERS:
        return False, 'Selected folder is outside the allowed accessible media directories.'

    local_dest.mkdir(parents=True, exist_ok=True)
    ok, output = _run_adb(['-s', serial, 'pull', remote_folder, str(local_dest)], timeout=120)
    if not ok:
        return False, output
    return True, f'Imported accessible media from {remote_folder}.'
