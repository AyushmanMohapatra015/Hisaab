import hashlib
import hmac
import secrets
import time
from pathlib import Path


class MediaSigner:
    def __init__(self, data_dir: Path):
        self.root = data_dir.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        key = self.root / ".media-key"
        try:
            with key.open("xb") as file:
                file.write(secrets.token_bytes(32))
        except FileExistsError:
            pass
        self.key = key.read_bytes()

    def url(self, path: Path):
        relative = path.resolve().relative_to(self.root).as_posix()
        expires = int(time.time()) + 300
        signature = hmac.new(self.key, f"{relative}|{expires}".encode(), hashlib.sha256).hexdigest()
        return f"/media/{relative}?expires={expires}&signature={signature}"

    def resolve(self, relative: str, expires: int, signature: str):
        expected = hmac.new(self.key, f"{relative}|{expires}".encode(), hashlib.sha256).hexdigest()
        path = (self.root / relative).resolve()
        if (
            not hmac.compare_digest(signature, expected)
            or expires < time.time()
            or not path.is_relative_to(self.root)
            or path.name.startswith(".")
            or not path.is_file()
        ):
            raise ValueError("invalid_media_link")
        return path
