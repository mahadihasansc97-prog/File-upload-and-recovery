from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import ConnectedDevice
from .services import SAFE_ANDROID_MEDIA_FOLDERS, detect_adb_devices, pull_authorized_folder


@login_required
def index_view(request):
    detection = detect_adb_devices()

    for dev in detection['devices']:
        ConnectedDevice.objects.update_or_create(
            user=request.user,
            serial_masked=dev['serial_masked'],
            defaults={
                'model_name': dev['model'],
                'android_version': dev['android_version'],
                'connection_type': 'adb_usb',
                'is_authorized': dev['authorized'],
                'accessible_folders': dev['accessible_folders'],
            },
        )

    saved_devices = ConnectedDevice.objects.filter(user=request.user)[:10]

    return render(
        request,
        'devices/index.html',
        {
            'adb_installed': detection['adb_installed'],
            'detected_devices': detection['devices'],
            'detection_message': detection['message'],
            'saved_devices': saved_devices,
            'allowed_folders': SAFE_ANDROID_MEDIA_FOLDERS,
        },
    )


@login_required
@require_POST
def import_from_device_view(request):
    serial = request.POST.get('serial', '').strip()
    remote_folder = request.POST.get('remote_folder', '').strip()
    consent = request.POST.get('user_consent') == 'on'

    if not consent:
        messages.error(request, 'Explicit user authorization is required before importing device files.')
        return redirect('devices:index')

    if not serial or not remote_folder:
        messages.error(request, 'Please select a device and an accessible media folder.')
        return redirect('devices:index')

    dest_dir = Path(settings.MEDIA_ROOT) / 'imports' / f'user_{request.user.id}' / 'adb_import'
    ok, msg = pull_authorized_folder(serial, remote_folder, dest_dir)
    if ok:
        messages.success(request, f"{msg} You can now scan this imported folder in the Scan Center.")
        request.session['last_imported_folder'] = str(dest_dir)
        return redirect('scanner:index')
    messages.error(request, msg)
    return redirect('devices:index')
