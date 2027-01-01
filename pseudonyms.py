import hashlib
import hmac
import json
import secrets
import threading
import uuid


class PseudonymStore:
    def __init__(
        self,
        tenant: str,
        grant_id: str
    ):
        self.tenant = tenant
        self.grant_id = grant_id
        self.aliases = {}
        self.secret_key = secrets.token_bytes(32)
        self.lock = threading.Lock()
        self.closed = False
    
    def _lookup_key(
        self,
        entity_type: str,
        value: str
    ) -> str:

        normalized_value = (
            value.strip()
            .casefold()
        )

        payload = json.dumps(
            [
                self.tenant,
                self.grant_id,
                entity_type,
                normalized_value
            ],
            separators=(",", ":"),
            ensure_ascii=False
        ).encode("utf-8")

        return hmac.new(
            self.secret_key,
            payload,
            hashlib.sha256
        ).hexdigest()
    

    def alias(
        self,
        entity_type: str,
        value: str
    ) -> str:

        with self.lock:
            if self.closed:
                raise RuntimeError(
                    "PRIVACY_SESSION_CLOSED"
                )

            key = self._lookup_key(
                entity_type,
                value
            )

            if key not in self.aliases:
                identifier = uuid.uuid4().hex[:12]
                self.aliases[key] = (
                    f"{entity_type}_{identifier}"
                )

            return self.aliases[key]
    

    def close(self):

        with self.lock:
            self.aliases.clear()
            self.secret_key = None
            self.closed = True
    
    
