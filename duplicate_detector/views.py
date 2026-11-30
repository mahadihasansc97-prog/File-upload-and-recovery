from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import DuplicateGroup, DuplicateMember
from .services import rebuild_duplicate_groups_for_user


@login_required
def index_view(request):
    groups = DuplicateGroup.objects.filter(user=request.user).prefetch_related('members__media_file')
    return render(request, 'duplicate_detector/index.html', {'groups': groups})


@login_required
@require_POST
def rescan_duplicates_view(request):
    count = rebuild_duplicate_groups_for_user(request.user)
    messages.success(request, f'Duplicate analysis complete. Found {count} files in duplicate groups.')
    return redirect('duplicate_detector:index')


@login_required
@require_POST
def mark_keep_view(request, member_id):
    member = get_object_or_404(DuplicateMember, id=member_id, group__user=request.user)
    DuplicateMember.objects.filter(group=member.group).update(is_marked_keep=False)
    member.is_marked_keep = True
    member.save()
    messages.info(
        request,
        f'Marked "{member.media_file.original_filename}" as your preferred copy to keep. No files were deleted.',
    )
    return redirect('duplicate_detector:index')
