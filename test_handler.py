import pytest
from handler import execute_action, handle_webhook

@pytest.fixture
def tenant():
    return {"tenant_id": "test_org_001", "access_token": "mock_token_abc"}

def test_validate_ncm_cest_compliance_success(tenant):
    payload = {
        "ncm_code": "8517.12.31",
        "cest_code": "21.054.00",
        "destination_state": "SP",
        "cfop_intended": "5102",
        "is_simples_nacional": True
    }
    result = execute_action("validate_ncm_cest_compliance", payload, tenant)
    
    assert result["status"] == "compliant"
    assert result["details"]["ncm_ok"] is True
    assert result["details"]["cest_ok"] is True
    assert result["details"]["cfop_ok"] is True
    assert "timestamp" in result["details"]

def test_simulate_tax_calculation_edge_cases(tenant):
    # Test Lucro Presumido (non-simples) outside SP/RJ/MG
    payload = {"is_simples_nacional": False, "destination_state": "PR"}
    result = execute_action("simulate_tax_calculation", payload, tenant)
    assert result["effective_rate"] == 0.18
    assert result["regime"] == "Lucro Presumido/Real"

    # Test Simples Nacional inside SP
    payload_sp = {"is_simples_nacional": True, "destination_state": "SP"}
    result_sp = execute_action("simulate_tax_calculation", payload_sp, tenant)
    assert result_sp["effective_rate"] == 0.06

def test_block_invalid_nfe_emission_logic(tenant):
    # Invalid CFOP for domestic state
    payload = {
        "ncm_code": "1234.56.78",
        "cfop_intended": "9999",
        "destination_state": "SP"
    }
    result = execute_action("block_invalid_nfe_emission", payload, tenant)
    assert result["blocked"] is True
    assert result["action_required"] is True
    assert result["reason"] == "CFOP/NCM mismatch"

def test_handle_webhook_order_created(tenant):
    webhook_payload = {
        "ncm": "1234.56.78",
        "cest": "12.345.67",
        "uf": "MG",
        "cfop": "6102"
    }
    result = handle_webhook("order.created", webhook_payload, tenant)
    
    assert result["handled"] is True
    assert result["event_type"] == "order.created"
    assert "audit_result" in result
    assert result["audit_result"]["status"] == "compliant"

def test_invalid_payload_resilience(tenant):
    with pytest.raises(ValueError, match="Invalid payload format"):
        execute_action("validate_ncm_cest_compliance", "not_a_dict", tenant)

def test_unknown_action_handling(tenant):
    result = execute_action("unknown_action", {}, tenant)
    assert "error" in result
    assert result["action"] == "unknown_action"

def test_boundary_ncm_cest_formats(tenant):
    # Test malformed patterns
    payload = {
        "ncm_code": "123.45.67", # Invalid (too short)
        "cest_code": "12.345.6", # Invalid (too short)
        "cfop_intended": "5102",
        "destination_state": "SP"
    }
    result = execute_action("validate_ncm_cest_compliance", payload, tenant)
    assert result["status"] == "non_compliant"
    assert result["details"]["ncm_ok"] is False
    assert result["details"]["cest_ok"] is False

def test_export_cfop_logic(tenant):
    # EX state requires CFOP starting with 7
    payload = {
        "ncm_code": "1234.56.78",
        "cest_code": "12.345.67",
        "destination_state": "EX",
        "cfop_intended": "7101"
    }
    result = execute_action("validate_ncm_cest_compliance", payload, tenant)
    assert result["details"]["cfop_ok"] is True
    
    payload["cfop_intended"] = "5102"
    result_fail = execute_action("validate_ncm_cest_compliance", payload, tenant)
    assert result_fail["details"]["cfop_ok"] is False