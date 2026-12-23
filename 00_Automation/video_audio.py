import glob
import os
import random
import re
import subprocess
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MUSIC_DIR = os.path.join(BASE_DIR, "nhac_nen")
MIN_AUDIO_PEAK_DB = -35.0
_checked_files: set[tuple[str, int, int]] = set()


def _audio_peak_db(file_path: str) -> float | None:
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=codec_type",
            "-of",
            "csv=p=0",
            file_path,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    if "audio" not in probe.stdout.splitlines():
        return None

    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            file_path,
            "-map",
            "0:a:0",
            "-af",
            "volumedetect",
            "-f",
            "null",
            os.devnull,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    match = re.search(r"max_volume:\s*(-?(?:\d+(?:\.\d+)?|inf))\s*dB", result.stderr)
    if not match:
        raise RuntimeError(f"Không đọc được mức âm thanh của video: {file_path}")
    peak = match.group(1)
    return float("-inf") if peak == "-inf" else float(peak)


def ensure_audible_audio(file_path: str) -> bool:
    file_path = os.path.abspath(file_path)
    stat = os.stat(file_path)
    cache_key = (file_path, stat.st_mtime_ns, stat.st_size)
    if cache_key in _checked_files:
        return False

    peak_db = _audio_peak_db(file_path)
    if peak_db is not None and peak_db >= MIN_AUDIO_PEAK_DB:
        _checked_files.add(cache_key)
        return False

    music_files = glob.glob(os.path.join(MUSIC_DIR, "**", "*.mp3"), recursive=True)
    if not music_files:
        raise FileNotFoundError(f"Không tìm thấy nhạc nền MP3 trong {MUSIC_DIR}")
    music_file = random.choice(music_files)

    temp_fd, temp_path = tempfile.mkstemp(
        prefix="video_audio_",
        suffix=".mp4",
        dir=os.path.dirname(file_path),
    )
    os.close(temp_fd)
    try:
        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostats",
            "-nostdin",
            "-y",
            "-i",
            file_path,
            "-stream_loop",
            "-1",
            "-i",
            music_file,
        ]
        if peak_db is None:
            audio_filter = "[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
        else:
            audio_filter = (
                "[1:a]volume=0.25[music];"
                "[0:a][music]amix=inputs=2:duration=longest:"
                "dropout_transition=2:normalize=0,"
                "loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
            )
        command.extend(
            [
                "-filter_complex",
                audio_filter,
                "-map",
                "0:v:0",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                "-movflags",
                "+faststart",
                "-f",
                "mp4",
                temp_path,
            ]
        )
        subprocess.run(command, check=True)
        updated_peak = _audio_peak_db(temp_path)
        if updated_peak is None or updated_peak < MIN_AUDIO_PEAK_DB:
            raise RuntimeError(f"Nhạc nền vẫn quá nhỏ sau khi xử lý: {file_path}")
        os.replace(temp_path, file_path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    updated_stat = os.stat(file_path)
    _checked_files.add((file_path, updated_stat.st_mtime_ns, updated_stat.st_size))
    print(f"Added or normalized background audio: {file_path}")
    return True
