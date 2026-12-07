"""Usage (inside the backend container or venv):
  python -m scripts.email_checks --email someone@example.com
  python -m scripts.email_checks --domains     # MX check for every startup website in the seed file"""
import argparse
import json
from pathlib import Path
from app.services import email_checks as ec

SEED = Path(__file__).resolve().parent.parent / "data" / "startups_seed.json"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--email"); ap.add_argument("--domains", action="store_true")
    a = ap.parse_args()
    if a.email:
        print(json.dumps(ec.assess(a.email), indent=2))
    if a.domains:
        for s in json.loads(SEED.read_text(encoding="utf-8")):
            d = ec.domain_of(s.get("website", ""))
            if not d:
                print(f"{s['name']:<14} website unknown, skipped"); continue
            r = ec.check_mx(d)
            print(f"{s['name']:<14} {d:<18} MX: {'yes ' + ', '.join(r['hosts'][:2]) if r['has_mx'] else 'NO'}  {r['error'] or ''}")
