from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlparse

from PIL import Image, ImageOps


FRAME_SRC_RE = re.compile(
    r'Images\s*\[\s*(\d+)\s*\]\.src\s*=\s*["\']([^"\']+)["\']',
    re.IGNORECASE,
)

FRAME_DELAY_RE = re.compile(
    r'\bFRAME_DELAY\s*=\s*(\d+)',
    re.IGNORECASE,
)


def parse_html_animation(html_path: Path) -> tuple[list[str], int]:
    """
    Legge un file HTML stile animazione Rhino e ritorna:
    - lista dei percorsi frame nell'ordine dichiarato
    - durata frame in millisecondi
    """
    text = html_path.read_text(encoding="utf-8", errors="replace")

    delay_match = FRAME_DELAY_RE.search(text)
    frame_delay_ms = int(delay_match.group(1)) if delay_match else 75

    found = []
    for match in FRAME_SRC_RE.finditer(text):
        index = int(match.group(1))
        src = match.group(2).strip()
        found.append((index, src))

    if not found:
        raise ValueError(
            "Non ho trovato righe del tipo Images[0].src = 'frame.jpg' nel file HTML."
        )

    found.sort(key=lambda item: item[0])
    return [src for _, src in found], frame_delay_ms


def normalize_src_to_relative_path(src: str) -> Path:
    """
    Converte src HTML in un path relativo utilizzabile localmente.
    Gestisce path URL-encoded e file://.
    """
    parsed = urlparse(src)

    if parsed.scheme == "file":
        return Path(unquote(parsed.path))

    # Per src relativi tipo "Animazione_00000.jpg"
    # oppure sottocartelle tipo "frames/Animazione_00000.jpg"
    src = unquote(src)
    return Path(src)


def resolve_frame_path(
    src: str,
    html_dir: Path,
    frames_dir: Path | None = None,
) -> Path:
    """
    Trova il file immagine corrispondente a uno src del file HTML.
    Se frames_dir è indicata, prova prima lì usando il nome file.
    Altrimenti usa il percorso relativo rispetto alla cartella dell'HTML.
    """
    rel = normalize_src_to_relative_path(src)

    candidates = []

    if frames_dir is not None:
        # Caso più comune: HTML da una parte, immagini dentro una cartella specifica.
        candidates.append(frames_dir / rel.name)
        # Caso in cui src contiene anche sottocartelle.
        candidates.append(frames_dir / rel)

    if rel.is_absolute():
        candidates.append(rel)
    else:
        candidates.append(html_dir / rel)
        candidates.append(html_dir / rel.name)

    for candidate in candidates:
        if candidate.exists():
            return candidate

    tried = "\n".join(f"  - {c}" for c in candidates)
    raise FileNotFoundError(f"Frame non trovato per src={src!r}. Percorsi provati:\n{tried}")


def load_frames(
    frame_paths: Iterable[Path],
    resize_to_first: bool = True,
) -> list[Image.Image]:
    """
    Carica i frame e li converte in RGB.
    Se le dimensioni differiscono, ridimensiona tutto al primo frame.
    """
    images: list[Image.Image] = []
    target_size: tuple[int, int] | None = None

    for path in frame_paths:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")

            if target_size is None:
                target_size = img.size
            elif resize_to_first and img.size != target_size:
                img = img.resize(target_size, Image.Resampling.LANCZOS)
            elif not resize_to_first and img.size != target_size:
                raise ValueError(
                    f"Dimensioni diverse: {path} ha {img.size}, atteso {target_size}."
                )

            images.append(img.copy())

    if not images:
        raise ValueError("Nessun frame caricato.")

    return images


def html_animation_to_gif(
    html: str | Path,
    output: str | Path,
    frames_dir: str | Path | None = None,
    delay_ms: int | None = None,
    loop: int = 0,
    optimize: bool = True,
    resize_to_first: bool = True,
) -> None:
    """
    Converte un HTML che elenca frame JPG/PNG in una GIF animata.

    Parametri:
    - html: file HTML dell'animazione.
    - output: file GIF da creare.
    - frames_dir: cartella che contiene i frame, se diversa dalla cartella dell'HTML.
    - delay_ms: durata di ogni frame; se None usa FRAME_DELAY trovato nell'HTML.
    - loop: 0 = loop infinito; 1 = una ripetizione; ecc.
    """
    html_path = Path(html).expanduser().resolve()
    output_path = Path(output).expanduser().resolve()
    frames_base = Path(frames_dir).expanduser().resolve() if frames_dir else None

    srcs, html_delay_ms = parse_html_animation(html_path)
    frame_duration = delay_ms if delay_ms is not None else html_delay_ms

    frame_paths = [
        resolve_frame_path(src, html_path.parent, frames_base)
        for src in srcs
    ]

    frames = load_frames(frame_paths, resize_to_first=resize_to_first)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    frames[0].save(
        output_path,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration,
        loop=loop,
        optimize=optimize,
        disposal=2,
    )

    seconds = len(frames) * frame_duration / 1000
    print(f"GIF creata: {output_path}")
    print(f"Frame: {len(frames)}")
    print(f"Durata frame: {frame_duration} ms")
    print(f"Durata totale circa: {seconds:.2f} s")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Converte un HTML di animazione basato su frame immagine in GIF."
    )

    parser.add_argument("html", help="File HTML, es. Animazione.html")
    parser.add_argument("output", help="File GIF da creare, es. Animazione.gif")

    parser.add_argument(
        "--frames-dir",
        default=None,
        help="Cartella dei frame se diversa da quella dell'HTML.",
    )
    parser.add_argument(
        "--delay-ms",
        type=int,
        default=None,
        help="Durata frame in millisecondi. Se omesso usa FRAME_DELAY dell'HTML.",
    )
    parser.add_argument(
        "--loop",
        type=int,
        default=0,
        help="0 = loop infinito.",
    )
    parser.add_argument(
        "--no-optimize",
        action="store_true",
        help="Disattiva ottimizzazione GIF.",
    )
    parser.add_argument(
        "--strict-size",
        action="store_true",
        help="Errore se i frame hanno dimensioni diverse, invece di ridimensionarli.",
    )

    args = parser.parse_args()

    html_animation_to_gif(
        html=args.html,
        output=args.output,
        frames_dir=args.frames_dir,
        delay_ms=args.delay_ms,
        loop=args.loop,
        optimize=not args.no_optimize,
        resize_to_first=not args.strict_size,
    )


if __name__ == "__main__":
    main()
