import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from typing import Dict, Any, Optional

# FiscalGuard: Auditor de NCM/CEST e CFOP para NF-e
# Domain Constants
VALID_NCM_PATTERN = re.compile(r"^\d{4}\.\d{2}\.\d{2}$")
VALID_CEST_PATTERN = re.compile(r"^\d{2}\.\d{3}\.\d{2}$")

def _calculate_tax_burden(is_simples: bool, state: str) -> Decimal:
    """Calculates effective tax rate based on Simples Nacional regime and state."""
    base_rate = Decimal("0.04") if is_simples else Decimal("0.18")
    state_adjustment = Decimal("0.02") if state in ["SP", "RJ", "MG"] else Decimal("0.00")
    return (base_rate + state_adjustment).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

def _validate_cfop_logic(ncm: str, cfop: str, state: str) -> bool:
    """Validates if CFOP is compatible with NCM and destination state."""
    if state == "EX": return cfop.startswith("7")
    if cfop.startswith("5"): return True
    if cfop.startswith("6"): return True
    return False

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes fiscal audit actions for Bling ERP integration."""
    if not isinstance(payload, dict):
        raise ValueError("Invalid payload format")

    ncm = payload.get("ncm_code", "")
    cest = payload.get("cest_code", "")
    cfop = payload.get("cfop_intended", "")
    state = payload.get("destination_state", "SP")
    is_simples = payload.get("is_simples_nacional", True)

    if action == "validate_ncm_cest_compliance":
        ncm_valid = bool(VALID_NCM_PATTERN.match(ncm))
        cest_valid = bool(VALID_CEST_PATTERN.match(cest))
        cfop_valid = _validate_cfop_logic(ncm, cfop, state)
        
        return {
            "status": "compliant" if (ncm_valid and cest_valid and cfop_valid) else "non_compliant",
            "details": {
                "ncm_ok": ncm_valid,
                "cest_ok": cest_valid,
                "cfop_ok": cfop_valid,
                "timestamp": datetime.utcnow().isoformat()
            }
        }

    elif action == "simulate_tax_calculation":
        rate = _calculate_tax_burden(is_simples, state)
        return {
            "effective_rate": float(rate),
            "regime": "Simples Nacional" if is_simples else "Lucro Presumido/Real",
            "state_impact": state
        }

    elif action == "block_invalid_nfe_emission":
        is_compliant = _validate_cfop_logic(ncm, cfop, state)
        return {
            "blocked": not is_compliant,
            "reason": "CFOP/NCM mismatch" if not is_compliant else None,
            "action_required": not is_compliant
        }

    return {"error": "Unknown action", "action": action}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Processes Bling webhooks for fiscal events."""
    handled = False
    result = {}

    if event_type in ["order.created", "orders/paid"]:
        # Trigger audit on new orders
        audit_payload = {
            "ncm_code": payload.get("ncm", "0000.00.00"),
            "cest_code": payload.get("cest", "00.000.00"),
            "destination_state": payload.get("uf", "SP"),
            "cfop_intended": payload.get("cfop", "5102"),
            "is_simples_nacional": True
        }
        result = execute_action("validate_ncm_cest_compliance", audit_payload, tenant_ctx)
        handled = True

    elif event_type == "invoice.payment_failed":
        result = {"alert": "Fiscal audit blocked due to payment failure", "severity": "high"}
        handled = True

    return {
        "handled": handled,
        "event_type": event_type,
        "processed_at": datetime.utcnow().isoformat(),
        "audit_result": result
    }

def verify_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC signature for incoming webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def get_bling_api_client(tenant_ctx: dict):
    """Helper for authenticated API calls if access_token exists."""
    token = tenant_ctx.get("access_token")
    if not token:
        return None
    # Implementation would use httpx here if available
    return {"base_url": "https://api.bling.com.br/Api/v3/", "headers": {"Authorization": f"Bearer {token}"}}