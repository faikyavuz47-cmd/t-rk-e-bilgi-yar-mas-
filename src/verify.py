
"""Üretilen videoyu teknik olarak doğrular."""

import json
import re
import subprocess


MAX_DURATION = 95.0
MIN_DURATION = 8.0
EXPECTED_WIDTH = 1080
EXPECTED_HEIGHT = 1920
EXPECTED_FPS = 30


def _run(cmd, binary=False):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=not binary,
        timeout=180
    )


def check(path, expected_dur=None):
    result = {
        "ok": False,
        "errors": []
    }

    try:
        probe = _run([
            "ffprobe",
            "-v", "error",
            "-print_format", "json",
            "-show_streams",
            "-show_format",
            path
        ])

        if probe.returncode != 0:
            result["errors"].append("Video dosyası açılamadı.")
            return result

        data = json.loads(probe.stdout)

        videos = [
            s for s in data.get("streams", [])
            if s.get("codec_type") == "video"
        ]

        audios = [
            s for s in data.get("streams", [])
            if s.get("codec_type") == "audio"
        ]

        if not videos:
            result["errors"].append("Video akışı bulunamadı.")

        if not audios:
            result["errors"].append("Ses akışı bulunamadı.")

        duration = float(data["format"]["duration"])
        result["duration"] = round(duration, 3)

        if duration < MIN_DURATION:
            result["errors"].append("Video çok kısa.")

        if duration > MAX_DURATION:
            result["errors"].append(
                f"Video çok uzun: {duration:.2f} saniye. "
                f"Üst sınır {MAX_DURATION:.0f} saniye."
            )

        if expected_dur is not None:
            if abs(duration - expected_dur) > 0.15:
                result["errors"].append(
                    "Video süresi beklenen süreyle uyuşmuyor."
                )

        if videos:
            video = videos[0]

            width = int(video.get("width", 0))
            height = int(video.get("height", 0))

            result["size"] = f"{width}x{height}"
            result["vcodec"] = video.get("codec_name")

            if (width, height) != (
                EXPECTED_WIDTH,
                EXPECTED_HEIGHT
            ):
                result["errors"].append(
                    "Çözünürlük 1080x1920 değil."
                )

            if video.get("codec_name") != "h264":
                result["errors"].append(
                    "Video codec H.264 değil."
                )

            fps_text = video.get("avg_frame_rate", "0/1")

            try:
                numerator, denominator = map(
                    int, fps_text.split("/")
                )
                fps = numerator / denominator
            except (ValueError, ZeroDivisionError):
                fps = 0

            result["fps"] = round(fps, 2)

            if abs(fps - EXPECTED_FPS) > 0.1:
                result["errors"].append(
                    "Video 30 FPS değil."
                )

        if audios:
            audio = audios[0]
            result["acodec"] = audio.get("codec_name")

            audio_duration = float(
                audio.get("duration", duration)
            )

            if abs(audio_duration - duration) > 0.2:
                result["errors"].append(
                    "Ses ve görüntü süreleri uyuşmuyor."
                )

        # Videonun tamamını çözerek bozuk kare kontrolü.
        decode = _run([
            "ffmpeg",
            "-v", "error",
            "-i", path,
            "-f", "null",
            "-"
        ])

        if decode.returncode != 0 or decode.stderr.strip():
            result["errors"].append(
                "Videoda çözme hatası var: "
                + decode.stderr.strip()[:150]
            )

        # Ses seviyesini kontrol et.
        volume = _run([
            "ffmpeg",
            "-hide_banner",
            "-i", path,
            "-vn",
            "-af", "volumedetect",
            "-f", "null",
            "-"
        ])

        volume_text = volume.stderr or ""

        mean = re.search(
            r"mean_volume:\s*(-?[\d.]+)\s*dB",
            volume_text
        )

        maximum = re.search(
            r"max_volume:\s*(-?[\d.]+)\s*dB",
            volume_text
        )

        if mean:
            mean_db = float(mean.group(1))
            max_db = (
                float(maximum.group(1))
                if maximum else None
            )

            result["mean_volume_db"] = mean_db
            result["max_volume_db"] = max_db

            if mean_db < -40:
                result["errors"].append(
                    "Ses seviyesi çok düşük."
                )

            if max_db is not None and max_db > -0.05:
                result["errors"].append(
                    "Ses seviyesinde kırpılma var."
                )
        else:
            result["errors"].append(
                "Ses seviyesi ölçülemedi."
            )

        # Farklı zamanlardaki karelerin siyah olup olmadığını kontrol et.
        brightness = []

        for point in (0.15, 0.50, 0.85):
            frame = _run([
                "ffmpeg",
                "-v", "error",
                "-ss", f"{duration * point:.2f}",
                "-i", path,
                "-frames:v", "1",
                "-vf", "scale=64:112,format=gray",
                "-f", "rawvideo",
                "-"
            ], binary=True)

            pixels = frame.stdout or b""

            if not pixels:
                brightness.append(0)
            else:
                brightness.append(
                    sum(pixels) / len(pixels)
                )

        result["frame_luma"] = [
            round(value, 1)
            for value in brightness
        ]

        if min(brightness) < 6:
            result["errors"].append(
                "Video kareleri neredeyse tamamen siyah."
            )

        result["ok"] = len(result["errors"]) == 0

    except Exception as error:
        result["errors"].append(
            f"Doğrulama hatası: {type(error).__name__}: {error}"
        )

    return result


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Kullanım: python verify.py video.mp4")
        sys.exit(1)

    report = check(sys.argv[1])

    print(json.dumps(
        report,
        ensure_ascii=False,
        indent=2
    ))

    sys.exit(0 if report["ok"] else 1)
