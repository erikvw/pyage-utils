import shutil
import subprocess
from pathlib import Path


def age_decrypt_to_bytes(
    encrypted_path: str | Path,
    identity_file: str | Path,
) -> bytes:
    """Decrypt to bytes to read straight into pandas.

    For example:

        import io
        import pandas as pd

        raw_bytes = decrypt_age_to_bytes("data.csv.age", "key.txt")
        df = pd.read_csv(io.BytesIO(raw_bytes))
        # or directly ...
        df = pd.read_parquet(
            io.BytesIO(age_decrypt_to_bytes(encrypted_path, age_folder / "key.txt"))
        )

    """
    age_bin = shutil.which("age")
    if age_bin is None:
        raise FileNotFoundError("age CLI not found on PATH")

    enc_file = Path(encrypted_path).resolve(strict=True)
    key_file = Path(identity_file).resolve(strict=True)

    if not enc_file.is_file():
        raise FileNotFoundError(f"Encrypted file not found: {enc_file}")
    if not key_file.is_file():
        raise FileNotFoundError(f"Identity file not found: {key_file}")

    cmd = [
        age_bin,
        "-d",
        "-i",
        str(key_file),
        str(enc_file),
    ]
    result = subprocess.run(cmd, check=True, capture_output=True)  # noqa: S603
    return result.stdout
