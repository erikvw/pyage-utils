# pyage-utils

A simple `subprocess.run()` wrapper to access `age`.

Install [age](https://github.com/FiloSottile/age) at the OS level, e.g. `brew install age`.

## Note

The `age` [README.md](https://github.com/FiloSottile/age/blob/main/README.md) places your private key in `key.txt` and a list of recipient keys in `recipients.txt`. I use these conventions below. Also, I run these commands in Jupyter notebooks and refer to the folder where I store the age files from the environment.

## Install

```bash
uv add pyage-utils
```

Requires Python 3.12+.

## Usage

Best to read `age_folder` from your environment:

```python
import os
from pathlib import Path

age_folder = Path(os.environ["AGE_FOLDER"])
```

Encrypt a file using a `recipients.txt`:

```python
from pathlib import Path
from pyage_utils import age_encrypt_file

path_parquet = Path("data.parquet")
parquet_encrypted_path = age_encrypt_file(
    path_parquet,
    age_folder / "recipients.txt",
)
print(parquet_encrypted_path)
```

The encrypted file is written next to the input as `data.parquet.age`. Pass `output_path` to write it elsewhere.

Decrypt using your `key.txt` as an IO stream into a pandas dataframe.
(This example needs `pandas` and `pyarrow`):

```python
import io
import pandas as pd
from pyage_utils import age_decrypt_to_bytes

df = pd.read_parquet(
    io.BytesIO(
        age_decrypt_to_bytes(
            parquet_encrypted_path,
            age_folder / "key.txt"
        )
    )
)
```

## Errors

- `FileNotFoundError`: `age` is not on PATH, or an input, key or recipients file is missing.
- `subprocess.CalledProcessError`: `age` failed, for example a wrong key. See `stderr` on the exception.
