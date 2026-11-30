"""Read NIH archives without unpacking the original image tree."""

from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile

from .io import atomic


def extract_metadata(root):
    archive = root / "release.zip"
    if not archive.is_file():
        return
    with ZipFile(archive) as bundle:
        names = bundle.namelist()
        for prefix, suffix in [("Data_Entry_2017", ".csv"), ("test_list", ".txt")]:
            matches = [
                name
                for name in names
                if PurePosixPath(name).name.startswith(prefix)
                and PurePosixPath(name).suffix == suffix
            ]
            if len(matches) != 1:
                raise ValueError(f"Expected one {prefix} file in {archive}")
            path = root / PurePosixPath(matches[0]).name
            data = bundle.read(matches[0])
            if path.exists() and path.read_bytes() != data:
                raise ValueError(f"Local {path.name} differs from the archive")
            if not path.exists():
                atomic(path, lambda tmp, data=data: tmp.write_bytes(data))


def cache_zip(archive, missing, targets, size, convert):
    with ZipFile(archive) as bundle:
        for entry in bundle.infolist():
            name = PurePosixPath(entry.filename).name
            if name in missing:
                convert(BytesIO(bundle.read(entry)), targets[name], size)
                missing.remove(name)
