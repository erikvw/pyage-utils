import shutil
import subprocess
from pathlib import Path


def age_encrypt_file(
    input_path: Path,
    recipients_file: Path,
    output_path: Path | None = None,
) -> Path:
    """Encrypts file to all public keys in the recipients file."""
    age_bin = shutil.which("age")
    if age_bin is None:
        raise FileNotFoundError("age CLI not found on PATH")
    in_file = Path(input_path).resolve(strict=True)
    rcpt_file = Path(recipients_file).resolve(strict=True)
    out_file = Path(f"{in_file}.age") if not output_path else Path(output_path).resolve()
    if not rcpt_file.is_file():
        raise FileNotFoundError(f"Recipients file not found: {rcpt_file}")
    cmd = [
        age_bin,
        "-R",
        rcpt_file,
        "-o",
        str(out_file),
        str(in_file),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)  # noqa: S603
    return out_file
