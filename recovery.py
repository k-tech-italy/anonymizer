import base64
import hashlib
import json
import os
import re
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

SCHEME = "anon-recovery-v1"


def derive_key(password, salt):
    return Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode("utf-8"))


def associated_data(document):
    return SCHEME.encode("ascii") + hashlib.sha256(document).digest()


def create(original, filename, document, password):
    name = filename.encode("utf-8")
    salt, nonce = os.urandom(16), os.urandom(12)
    payload = struct.pack(">H", len(name)) + name + original
    encrypted = AESGCM(derive_key(password, salt)).encrypt(nonce, payload, associated_data(document))
    return json.dumps({
        "format": SCHEME,
        "data": base64.b64encode(salt + nonce + encrypted).decode("ascii"),
    }, separators=(",", ":")).encode("ascii")


def restore(document, recovery_file, password):
    try:
        envelope = json.loads(recovery_file)
        if not isinstance(envelope, dict) or envelope.get("format") != SCHEME:
            raise ValueError
        data = base64.b64decode(envelope["data"], validate=True)
        if len(data) < 47:
            raise ValueError
        salt, nonce, ciphertext = data[:16], data[16:28], data[28:]
        payload = AESGCM(derive_key(password, salt)).decrypt(nonce, ciphertext, associated_data(document))
        size = struct.unpack_from(">H", payload)[0]
        filename = payload[2:2 + size].decode("utf-8")
        original = payload[2 + size:]
        if not original or not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}\.(pdf|docx|xlsx)", filename):
            raise ValueError
        return original, filename
    except (InvalidTag, ValueError, KeyError, TypeError, struct.error):
        raise ValueError("Ripristino fallito. Verifica la password e usa il documento pseudonimizzato appena esportato con il suo JSON.") from None
