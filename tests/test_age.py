import io
import shutil
import subprocess
from pathlib import Path

import pytest

from pyage_utils import age_decrypt_to_bytes, age_encrypt_file

pytestmark = pytest.mark.skipif(
    not (shutil.which("age") and shutil.which("age-keygen")),
    reason="age CLI not installed",
)


def make_identity(folder: Path, name: str = "key.txt") -> tuple[Path, str]:
    """Create an age identity file and return its path and public key."""
    key = folder / name
    subprocess.run(["age-keygen", "-o", str(key)], check=True, capture_output=True)
    pub = subprocess.run(
        ["age-keygen", "-y", str(key)], check=True, capture_output=True, text=True
    ).stdout.strip()
    return key, pub


@pytest.fixture
def keys(tmp_path: Path) -> tuple[Path, Path]:
    key, pub = make_identity(tmp_path)
    recipients = tmp_path / "recipients.txt"
    recipients.write_text(f"{pub}\n")
    return key, recipients


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    p = tmp_path / "data.csv"
    p.write_text("subject_identifier,visit_code\n101-001,1000\n")
    return p


def test_roundtrip(plain: Path, keys: tuple[Path, Path]) -> None:
    key, recipients = keys
    enc = age_encrypt_file(plain, recipients)
    assert age_decrypt_to_bytes(enc, key) == plain.read_bytes()


def test_default_output_path_and_ciphertext(
    plain: Path, keys: tuple[Path, Path]
) -> None:
    _, recipients = keys
    enc = age_encrypt_file(plain, recipients)
    assert enc == plain.resolve().with_name("data.csv.age")
    assert enc.read_bytes().startswith(b"age-encryption.org/v1")
    assert b"101-001" not in enc.read_bytes()


def test_explicit_output_path(
    plain: Path, keys: tuple[Path, Path], tmp_path: Path
) -> None:
    _, recipients = keys
    out = tmp_path / "elsewhere.age"
    assert age_encrypt_file(plain, recipients, out) == out.resolve()
    assert out.exists()
    assert not plain.with_name("data.csv.age").exists()


def test_accepts_str_paths(plain: Path, keys: tuple[Path, Path]) -> None:
    key, recipients = keys
    enc = age_encrypt_file(str(plain), str(recipients))
    assert age_decrypt_to_bytes(str(enc), str(key)) == plain.read_bytes()


def test_binary_content_roundtrip(tmp_path: Path, keys: tuple[Path, Path]) -> None:
    key, recipients = keys
    p = tmp_path / "blob.bin"
    p.write_bytes(bytes(range(256)) * 10)
    assert age_decrypt_to_bytes(age_encrypt_file(p, recipients), key) == p.read_bytes()


def test_every_recipient_can_decrypt(plain: Path, tmp_path: Path) -> None:
    key_a, pub_a = make_identity(tmp_path, "a.txt")
    key_b, pub_b = make_identity(tmp_path, "b.txt")
    recipients = tmp_path / "recipients.txt"
    recipients.write_text(f"# team\n{pub_a}\n{pub_b}\n")
    enc = age_encrypt_file(plain, recipients)
    assert age_decrypt_to_bytes(enc, key_a) == plain.read_bytes()
    assert age_decrypt_to_bytes(enc, key_b) == plain.read_bytes()


def test_wrong_identity_raises(
    plain: Path, keys: tuple[Path, Path], tmp_path: Path
) -> None:
    _, recipients = keys
    other_key, _ = make_identity(tmp_path, "other.txt")
    enc = age_encrypt_file(plain, recipients)
    with pytest.raises(subprocess.CalledProcessError):
        age_decrypt_to_bytes(enc, other_key)


def test_encrypt_missing_input(keys: tuple[Path, Path], tmp_path: Path) -> None:
    _, recipients = keys
    with pytest.raises(FileNotFoundError):
        age_encrypt_file(tmp_path / "nope.csv", recipients)


def test_encrypt_missing_recipients(plain: Path, tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        age_encrypt_file(plain, tmp_path / "nope.txt")


def test_decrypt_missing_encrypted(keys: tuple[Path, Path], tmp_path: Path) -> None:
    key, _ = keys
    with pytest.raises(FileNotFoundError):
        age_decrypt_to_bytes(tmp_path / "nope.age", key)


def test_decrypt_missing_identity(
    plain: Path, keys: tuple[Path, Path], tmp_path: Path
) -> None:
    _, recipients = keys
    enc = age_encrypt_file(plain, recipients)
    with pytest.raises(FileNotFoundError):
        age_decrypt_to_bytes(enc, tmp_path / "nope.txt")


def test_directory_as_recipients_file(plain: Path, tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Recipients file not found"):
        age_encrypt_file(plain, tmp_path)


def test_directory_as_identity_file(
    plain: Path, keys: tuple[Path, Path], tmp_path: Path
) -> None:
    _, recipients = keys
    enc = age_encrypt_file(plain, recipients)
    with pytest.raises(FileNotFoundError, match="Identity file not found"):
        age_decrypt_to_bytes(enc, tmp_path)


def test_output_dir_missing_raises(
    plain: Path, keys: tuple[Path, Path], tmp_path: Path
) -> None:
    _, recipients = keys
    with pytest.raises(subprocess.CalledProcessError):
        age_encrypt_file(plain, recipients, tmp_path / "no_such_dir" / "out.age")


def test_age_not_on_path(
    plain: Path, keys: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    # patch shutil itself: pyage_utils.age_encrypt_file resolves to the
    # function, not the module, because __init__ re-exports it.
    key, recipients = keys
    monkeypatch.setattr("shutil.which", lambda _: None)
    with pytest.raises(FileNotFoundError, match="age CLI not found"):
        age_encrypt_file(plain, recipients)
    with pytest.raises(FileNotFoundError, match="age CLI not found"):
        age_decrypt_to_bytes(plain, key)


def test_decrypt_into_pandas(plain: Path, keys: tuple[Path, Path]) -> None:
    pd = pytest.importorskip("pandas")
    key, recipients = keys
    raw = age_decrypt_to_bytes(age_encrypt_file(plain, recipients), key)
    df = pd.read_csv(io.BytesIO(raw))
    assert df.shape == (1, 2)
