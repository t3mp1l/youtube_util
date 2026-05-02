import sys
from pathlib import Path

import click

from core.meta_cleaner import PILLOW_AVAILABLE, strip_audio_tags, strip_cover_art_exif
from core.video_processor import get_video_metadata, strip_video_metadata

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".m4v", ".flv"}


def build_output_path(input_path: Path, output_dir: Path | None = None) -> Path:
    filename = f"{input_path.stem}_clean{input_path.suffix}"
    parent = output_dir if output_dir else input_path.parent
    return parent / filename


def collect_input_files(paths: tuple[str, ...]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for ext in VIDEO_EXTENSIONS:
                found.extend(sorted(p.glob(f"*{ext}")))
                found.extend(sorted(p.glob(f"*{ext.upper()}")))
        else:
            found.append(p)

    seen: set[Path] = set()
    result: list[Path] = []
    for f in found:
        if f not in seen:
            seen.add(f)
            result.append(f)
    return result


def print_metadata_report(label: str, meta: dict) -> None:
    format_tags = meta.get("format_tags", {})
    streams_tags = meta.get("streams_tags", [])

    click.echo(f"\n  {label}:")
    if format_tags:
        click.echo("  Теги контейнера:")
        for k, v in format_tags.items():
            click.echo(f"    {k}: {v}")
    else:
        click.echo("  Теги контейнера: отсутствуют")

    if streams_tags:
        click.echo("  Теги потоков:")
        for i, tags in enumerate(streams_tags):
            for k, v in tags.items():
                click.echo(f"    [поток {i}] {k}: {v}")
    else:
        click.echo("  Теги потоков: отсутствуют")


def process_one(
    input_path: Path,
    output_path: Path,
    fast: bool,
    video_codec: str,
    audio_codec: str,
    crf: int,
    verbose: bool,
) -> bool:
    mode = "stream copy (быстрый)" if fast else f"перекодирование ({video_codec}, CRF={crf})"
    click.echo(f"  Вход:  {input_path}")
    click.echo(f"  Выход: {output_path}")
    click.echo(f"  Режим: {mode}")

    click.echo("  Метаданные ДО:")
    try:
        before = get_video_metadata(str(input_path))
        tags_before = len(before.get("format_tags", {}))
        click.echo(f"    Тегов контейнера: {tags_before}")
    except RuntimeError as e:
        click.echo(f"    Не удалось прочитать: {e}", err=True)

    click.echo("  Обработка FFmpeg...")
    try:
        strip_video_metadata(
            input_path=str(input_path),
            output_path=str(output_path),
            fast=fast,
            video_codec=video_codec,
            audio_codec=audio_codec,
            crf=crf,
            verbose=verbose,
        )
        click.echo("  FFmpeg: готово")
    except (FileNotFoundError, RuntimeError) as e:
        click.echo(f"  Ошибка FFmpeg: {e}", err=True)
        return False

    try:
        result = strip_audio_tags(str(output_path))
        removed = result.get("removed", 0)
        if removed:
            click.echo(f"  mutagen: удалено аудио-тегов: {removed}")
    except Exception as e:
        click.echo(f"  mutagen (не критично): {e}", err=True)

    if PILLOW_AVAILABLE:
        try:
            if strip_cover_art_exif(str(output_path)):
                click.echo("  Pillow: обложка очищена.")
        except Exception as e:
            click.echo(f"  Pillow (не критично): {e}", err=True)

    click.echo("  Метаданные ПОСЛЕ:")
    try:
        after = get_video_metadata(str(output_path))
        tags_after = len(after.get("format_tags", {}))
        click.echo(f"    Тегов контейнера: {tags_after}")
    except RuntimeError:
        pass

    return True


@click.command()
@click.argument("input_files", nargs=-1, required=True)
@click.option("-o", "--output", default=None, help="Путь для сохранения (только при одном входном файле).")
@click.option("--output-dir", default=None, type=click.Path(file_okay=False), help="Папка для сохранения результатов.")
@click.option("--video-codec", default="libx264", show_default=True, help="Видеокодек для перекодирования.")
@click.option("--audio-codec", default="aac", show_default=True, help="Аудиокодек для перекодирования.")
@click.option("--crf", default=18, show_default=True, type=click.IntRange(0, 51), help="Качество видео (0=без потерь, 51=худшее).")
@click.option("--fast", is_flag=True, default=False, help="Stream copy без перекодирования (секунды вместо минут).")
@click.option("--check", is_flag=True, default=False, help="Только проверить метаданные, не обрабатывать файлы.")
@click.option("--verbose", "-v", is_flag=True, default=False, help="Показывать подробный вывод FFmpeg.")
def process(
    input_files: tuple[str, ...],
    output: str | None,
    output_dir: str | None,
    video_codec: str,
    audio_codec: str,
    crf: int,
    fast: bool,
    check: bool,
    verbose: bool,
) -> None:
    """Удаляет все метаданные из видеофайлов.

    \b
    INPUT_FILES — один или несколько файлов, папок или их комбинация:
      python main.py video.mp4
      python main.py video1.mp4 video2.mp4
      python main.py videos/
      python main.py videos/ extra.mp4 --output-dir cleaned/
    """
    files = collect_input_files(input_files)

    if not files:
        click.echo("Не найдено видеофайлов для обработки.", err=True)
        sys.exit(1)

    if output and len(files) > 1:
        click.echo(
            "Ошибка: -o/--output можно использовать только с одним файлом. "
            "Для нескольких файлов используйте --output-dir.",
            err=True,
        )
        sys.exit(1)

    out_dir = Path(output_dir) if output_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    if check:
        has_errors = False
        for f in files:
            click.echo(f"\nПроверка: {f.name}")
            try:
                meta = get_video_metadata(str(f))
                print_metadata_report("Метаданные", meta)
            except RuntimeError as e:
                click.echo(f"  Ошибка: {e}", err=True)
                has_errors = True
        if has_errors:
            sys.exit(1)
        return

    total = len(files)
    succeeded: list[Path] = []
    failed: list[Path] = []

    for idx, input_path in enumerate(files, start=1):
        click.echo(f"\n[{idx}/{total}] {input_path.name}")
        click.echo("-" * 50)

        if output and total == 1:
            out_path = Path(output)
        else:
            out_path = build_output_path(input_path, out_dir)

        ok = process_one(
            input_path=input_path,
            output_path=out_path,
            fast=fast,
            video_codec=video_codec,
            audio_codec=audio_codec,
            crf=crf,
            verbose=verbose,
        )

        if ok:
            succeeded.append(out_path)
        else:
            failed.append(input_path)

    click.echo("\n" + "=" * 50)
    click.echo(f"Итог: {len(succeeded)}/{total} файлов обработано успешно.")
    if failed:
        click.echo("Не удалось обработать:")
        for f in failed:
            click.echo(f"  - {f}")
        sys.exit(1)


if __name__ == "__main__":
    process()
