# FiscalGuard: Auditor de NCM/CEST e CFOP para NF-e (BLING)

Automatiza a auditoria preventiva de tributação cruzando o NCM/CEST do produto com a matriz de CFOP do Bling, bloqueando a emissão de NF-e com erros de alíquota ou substituição tributária antes do envio à SEFAZ.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/bling/fiscalguard-auditor-de-ncm-cest-e-cfop-para
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/bling/fiscalguard-auditor-de-ncm-cest-e-cfop-para/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/bling/fiscalguard-auditor-de-ncm-cest-e-cfop-para`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/fiscalguard-auditor-de-ncm-cest-e-cfop-para/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
