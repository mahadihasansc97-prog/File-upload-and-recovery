from collections import defaultdict
import imagehash
from scanner.models import ScannedMediaFile
from .models import DuplicateGroup, DuplicateMember


def rebuild_duplicate_groups_for_user(user) -> int:
    """
    Detect exact SHA-256 duplicates and visually similar images (pHash) for a user.
    Never deletes any files automatically. Returns total duplicate file count.
    """
    DuplicateGroup.objects.filter(user=user).delete()
    files = list(ScannedMediaFile.objects.filter(user=user).exclude(sha256_hash=''))

    sha_buckets = defaultdict(list)
    for f in files:
        sha_buckets[f.sha256_hash].append(f)

    duplicate_file_ids = set()

    for sha, bucket in sha_buckets.items():
        if len(bucket) >= 2:
            grp = DuplicateGroup.objects.create(
                user=user,
                group_type='exact_sha256',
                hash_value=sha,
                file_count=len(bucket),
            )
            for idx, item in enumerate(bucket):
                DuplicateMember.objects.create(
                    group=grp,
                    media_file=item,
                    is_marked_keep=(idx == 0),
                )
                duplicate_file_ids.add(item.id)

    # Perceptual hash grouping for non-exact-duplicate images
    if getattr(user.profile, 'enable_perceptual_hashing', True):
        images = [f for f in files if f.media_type == 'image' and f.perceptual_hash]
        visited = set()
        for i, img_a in enumerate(images):
            if img_a.id in visited:
                continue
            try:
                hash_a = imagehash.hex_to_hash(img_a.perceptual_hash)
            except Exception:
                continue

            cluster = [img_a]
            for img_b in images[i + 1:]:
                if img_b.id in visited or img_b.sha256_hash == img_a.sha256_hash:
                    continue
                try:
                    hash_b = imagehash.hex_to_hash(img_b.perceptual_hash)
                except Exception:
                    continue
                if (hash_a - hash_b) <= 6:
                    cluster.append(img_b)
                    visited.add(img_b.id)

            if len(cluster) >= 2:
                visited.add(img_a.id)
                grp = DuplicateGroup.objects.create(
                    user=user,
                    group_type='perceptual_similar',
                    hash_value=img_a.perceptual_hash,
                    file_count=len(cluster),
                )
                for idx, item in enumerate(cluster):
                    DuplicateMember.objects.create(
                        group=grp,
                        media_file=item,
                        is_marked_keep=(idx == 0),
                    )
                    duplicate_file_ids.add(item.id)

    return len(duplicate_file_ids)
