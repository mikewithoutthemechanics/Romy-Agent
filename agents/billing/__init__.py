"""
Billing Agent
Handle invoicing and payments
"""

import os
import httpx

SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

def supabase_request(method: str, endpoint: str, data=None):
    headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
    url = f"https://vtovgrtlxekmshgxhmim.supabase.co/rest/v1/{endpoint}"
    with httpx.Client() as client:
        if method == "GET": r = client.get(url, headers=headers)
        elif method == "POST": r = client.post(url, headers=headers, json=data)
        return r.json()

def create_invoice(lead_id: str, amount: int, description: str):
    """Create an invoice for a client"""
    leads = supabase_request("GET", f"romy_leads?id=eq.{lead_id}")
    if not leads: return {"error": "Lead not found"}
    lead = leads[0]
    print(f"💰 Creating invoice for: {lead.get('company', 'Unknown')}")
    
    doc_data = {
        "name": f"Invoice - {lead.get('company')}",
        "type": "invoice",
        "lead_id": lead_id,
        "content": f"""
# INVOICE
## Agentcy (Pty) Ltd

Bill To: {lead.get('company')}
Contact: {lead.get('name')}
Email: {lead.get('email')}

Description: {description}
Amount: R{amount:,}.00
VAT (15%): R{amount*15//100:.0f}
TOTAL: R{amount + amount*15//100:.0f}

Payment Terms: Net 30
Bank Details: [To be configured]
        """.strip()
    }
    doc = supabase_request("POST", "romy_documents", doc_data)
    supabase_request("POST", "romy_agent_logs", {"agent_name": "billing", "action": "create_invoice", "lead_id": lead_id, "details": {"amount": amount}})
    supabase_request("POST", "romy_notifications", {"recipient": "+27837915429", "channel": "whatsapp", "message": f"💰 Invoice created for {lead.get('company')}: R{amount:,}", "status": "pending"})
    return {"invoice_id": doc[0]["id"], "amount": amount}

if __name__ == "__main__":
    import sys, json
    if len(sys.argv) > 2:
        result = create_invoice(sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "Services")
        print(json.dumps(result, indent=2))