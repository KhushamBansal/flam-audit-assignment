"""Restore the exact FLORES-200 subset, without unpacking arbitrary paths."""

import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
LANGS = "eng_Latn hin_Deva kan_Knda tam_Taml tel_Telu ben_Beng mar_Deva".split()
FILES = ["metadata_devtest.tsv"] + [f"devtest/{lang}.devtest" for lang in LANGS]
URL = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
SHA = "b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6"


def restore(archive):
    if hashlib.sha256(archive).hexdigest() != SHA:
        raise ValueError("Unexpected archive checksum")
    DATA.mkdir(exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for name in FILES:
            raw = tar.extractfile("./flores200_dataset/" + name).read()
            (DATA / Path(name).name).write_bytes(raw)
            print(name, len(raw.splitlines()))


if __name__ == "__main__":
    restore(
        Path(sys.argv[1]).read_bytes()
        if len(sys.argv) > 1
        else urllib.request.urlopen(URL, timeout=90).read()
    )
