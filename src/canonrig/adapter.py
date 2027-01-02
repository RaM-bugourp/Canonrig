"""Offline adapters. Neither adapter has a network entry point."""
import hashlib
from dataclasses import asdict, dataclass

from .errors import CANONRIGError
from .util import canonical_json

ERROR_CODES = {"TIMEOUT", "INPUT_INVALID", "OUTPUT_INVALID", "SCOPE_DENIED", "PRECONDITION_FAILED", "POSTCONDITION_FAILED", "FIXTURE_ERROR", "CONTRACT_MISMATCH", "IDEMPOTENCY_REQUIRED", "SHADOW_MISMATCH"}

def value_digest(value):
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()

@dataclass
class AdapterResult:
    status: str
    output: object
    error_code: str | None
    error_detail: str | None
    request_digest: str
    response_digest: str | None
    adapter_id: str
    adapter_version: str
    def json(self): return asdict(self)

class FixtureAdapter:
    adapter_id = "canonrig.fixture"
    adapter_version = "0.4.0"
    def prepare(self, step, contract): return step["input"]
    def execute(self, request, fixture, contract):
        if fixture.get("timeout") or fixture.get("elapsed_ms", 0) > contract["timeout_ms"]:
            return None, "TIMEOUT", "fixture exceeded contract timeout"
        if "error" in fixture: return None, "FIXTURE_ERROR", "fixture declared an error"
        return fixture.get("output"), None, None
    def verify(self, request, response, fixture, contract): return None

class ShadowAdapter(FixtureAdapter):
    adapter_id = "canonrig.shadow"
    def prepare(self, step, contract):
        request = step["fixture"].get("request")
        if value_digest(request) != value_digest(step["input"]): raise CANONRIGError("SHADOW_MISMATCH")
        return request
    def execute(self, request, fixture, contract):
        if fixture.get("timeout") or fixture.get("elapsed_ms", 0) > contract["timeout_ms"]: return None, "TIMEOUT", "shadow fixture exceeded contract timeout"
        return fixture.get("response"), None, None
    def verify(self, request, response, fixture, contract):
        if "output" in fixture and value_digest(response) != value_digest(fixture["output"]): return "SHADOW_MISMATCH"
        return None
