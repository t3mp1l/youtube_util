import ffmpeg
from pathlib import Path


DEFAULT_VIDEO_CODEC = "libx264"
DEFAULT_AUDIO_CODEC = "aac"
DEFAULT_CRF = 18

_COMMON_OUTPUT_ARGS = {
    "map_metadata": -1,
    **{"map_metadata:s": -1},
    "map_chapters": -1,
}


def strip_video_metadata(
    input_path: str,
    output_path: str,
    fast: bool = False,
    video_codec: str = DEFAULT_VIDEO_CODEC,
    audio_codec: str = DEFAULT_AUDIO_CODEC,
    crf: int = DEFAULT_CRF,
    verbose: bool = False,
) -> None:
    if not Path(input_path).exists():
        raise FileNotFoundError(f"Файл не найден: {input_path}")

    try:
        stream = ffmpeg.input(str(input_path))

        if fast:
            output_args = {
                **_COMMON_OUTPUT_ARGS,
                "vcodec": "copy",
                "acodec": "copy",
            }
        else:
            output_args = {
                **_COMMON_OUTPUT_ARGS,
                "vcodec": video_codec,
                "acodec": audio_codec,
                "crf": crf,
                "fflags": "+bitexact",
                "flags": "+bitexact",
            }
            if video_codec == "libx264":
                output_args["movflags"] = "+faststart"

        out = ffmpeg.overwrite_output(
            ffmpeg.output(stream, str(output_path), **output_args)
        )

        ffmpeg.run(
            out,
            capture_stdout=True,
            capture_stderr=not verbose,
        )

    except ffmpeg.Error as e:
        stderr = e.stderr.decode("utf-8", errors="replace") if e.stderr else "(вывод отображён в терминале выше)"
        raise RuntimeError(f"Ошибка FFmpeg:\n{stderr}") from e


def get_video_metadata(input_path: str) -> dict:
    try:
        probe = ffmpeg.probe(str(input_path))
        return {
            "format_tags": probe.get("format", {}).get("tags", {}),
            "streams_tags": [
                s["tags"] for s in probe.get("streams", []) if s.get("tags")
            ],
        }
    except ffmpeg.Error as e:
        raise RuntimeError(f"Ошибка ffprobe: {e}") from e
