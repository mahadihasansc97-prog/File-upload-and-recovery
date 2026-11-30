import io
from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from media_analyzer.models import FileIntegrityResult
from recovery.models import RecoveryExportRecord
from scanner.models import ScanSession, ScannedMediaFile
from .models import GeneratedReport


def generate_pdf_report(user, scan_session=None, title: str = '') -> GeneratedReport:
    """Build a ReportLab PDF audit report for a user's scan and export activity."""
    if scan_session:
        files_qs = ScannedMediaFile.objects.filter(user=user, scan_session=scan_session)
        report_title = title or f"DeepRecover AI Report - Scan #{scan_session.id}"
    else:
        files_qs = ScannedMediaFile.objects.filter(user=user)
        report_title = title or f"DeepRecover AI Full Audit Report ({timezone.now():%Y-%m-%d})"

    total_files = files_qs.count()
    photos_count = files_qs.filter(media_type='image').count()
    videos_count = files_qs.filter(media_type='video').count()
    valid_files = FileIntegrityResult.objects.filter(media_file__in=files_qs, status='valid').count()
    corrupted_files = FileIntegrityResult.objects.filter(
        media_file__in=files_qs,
        status__in=['corrupted', 'partially_readable', 'unsupported'],
    ).count()
    exported_files = RecoveryExportRecord.objects.filter(
        user=user,
        media_file__in=files_qs,
        status='exported',
    ).count()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=report_title)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>{report_title}</b>", styles['Title']),
        Paragraph(f"Generated for user: {user.username} | {timezone.now():%Y-%m-%d %H:%M UTC}", styles['Normal']),
        Spacer(1, 14),
        Paragraph("<b>1. Summary Metrics</b>", styles['Heading2']),
    ]

    summary_table = Table([
        ['Metric', 'Count'],
        ['Total Scanned Files', str(total_files)],
        ['Photos Found', str(photos_count)],
        ['Videos Found', str(videos_count)],
        ['Valid / Readable Files', str(valid_files)],
        ['Corrupted / Incomplete / Unsupported', str(corrupted_files)],
        ['Safely Exported Files', str(exported_files)],
    ], colWidths=[280, 140])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#131b2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("<b>2. Technical Transparency Note</b>", styles['Heading2']))
    elements.append(Paragraph(
        "DeepRecover AI distinguishes between accessible media discovery, backup archive extraction, "
        "and integrity checking. Modern Android encryption, TRIM, and filesystem restrictions prevent "
        "software-only recovery of permanently overwritten internal storage.",
        styles['Normal'],
    ))

    doc.build(elements)

    report = GeneratedReport(
        user=user,
        scan_session=scan_session,
        title=report_title[:255],
        total_files=total_files,
        valid_files=valid_files,
        corrupted_files=corrupted_files,
        exported_files=exported_files,
    )
    report.pdf_file.save('report.pdf', ContentFile(buf.getvalue()), save=False)
    report.save()
    return report
