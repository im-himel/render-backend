# Which links a file gets: playable video -> watch, download page, direct. Others -> download page, direct.
import os

PLAYABLE_EXT = {".mp4", ".m4v", ".mkv", ".webm", ".mov", ".ts"}
PLAYABLE_MIME = {"video/mp4", "video/webm", "video/x-matroska", "video/quicktime", "video/mp2t"}
OTHER_VIDEO_EXT = {".avi", ".wmv", ".flv", ".mpg", ".mpeg", ".3gp", ".vob"}


def is_playable(file_name, mime_type):
    ext = os.path.splitext(file_name or "")[1].lower()
    if ext in PLAYABLE_EXT:
        return True
    return ext not in OTHER_VIDEO_EXT and (mime_type or "") in PLAYABLE_MIME
