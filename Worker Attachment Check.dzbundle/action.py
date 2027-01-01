# Dropzone Action Info
# Name: Worker Attachment Check
# Description: Check sizes and flag matching filenames before sending files with Skydive Worker.
# Handles: Files
# Creator: Octer
# URL: https://github.com/octer-ai/skydive_worker
# Events: Clicked, Dragged
# SkipConfig: Yes
# RunsSandboxed: Yes
# Version: 1.0.0
# UniqueID: 917213562
# MinDropzoneVersion: 5.0

import os
import re
import stat
import unicodedata
from collections import Counter

MIB = 1024 * 1024
HELP = ("Drop regular files here. Attachments must be nonempty and at most "
        "30 MiB each. PNG, JPEG, GIF and WebP previews can be up to 10 MiB. "
        "Image hints use extensions only. Nothing is uploaded.")


def staged_name(name):
    # Mirror skydive_worker/workbench.py clean_name before comparing names.
    clean = re.sub(r'[\\/:,\x00-\x1f\u202a-\u202e\u2066-\u2069]', '_', name)
    return unicodedata.normalize('NFC', clean.strip(' .')[-75:] or 'attachment')


def check(path):
    try:
        info = os.lstat(path)
    except OSError:
        return None, 'Unavailable'
    if not stat.S_ISREG(info.st_mode):
        return None, 'Skipped (not a regular file)'
    if not info.st_size:
        return None, 'Empty'
    if info.st_size > 30 * MIB:
        return None, 'Over 30 MiB'
    name = os.path.basename(path)
    hint = 'Attachment'
    if name.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
        if info.st_size <= 10 * MIB:
            hint = 'Image or attachment'
        else:
            hint = 'Attachment (over 10 MiB)'
    return staged_name(name), hint


def report(paths):
    rows = [(path, *check(path)) for path in paths]
    names = Counter(name for _, name, _ in rows if name)
    fit = sum(names.values())
    matches = sum(n for n in names.values() if n > 1)
    title = f'{fit} of {len(rows)} fit as attachments'
    details = []
    for index, (path, name, hint) in enumerate(rows, 1):
        label = ''.join(c if c.isprintable() else '?' for c in os.path.basename(path))
        if len(label) > 44:
            label = label[:20] + '…' + label[-20:]
        duplicate = names[name] > 1
        if duplicate:
            hint = 'Matching name · ' + hint
        priority = 0 if not name else 1 if duplicate else 2
        details.append((priority, index, f'{index}. {label} — {hint}'))
    lines = [line for _, _, line in sorted(details)[:8]]
    if len(rows) > 8:
        lines.append(f'… and {len(rows) - 8} more. Drop smaller batches for details.')
    if matches:
        lines.append(f'\n{matches} files share names after staging. Rename to distinguish them.')
    lines.append('\nImage hints use extensions only. No files sent.')
    return title, '\n'.join(lines)


def dragged():
    dz.begin('Checking attachments…')
    title, message = report(items)
    dz.alert(title, message)
    dz.finish(title)
    dz.url(False)


def clicked():
    dz.alert('Worker Attachment Check', HELP)
    dz.finish('Drop files to check them')
    dz.url(False)
