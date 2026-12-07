"""Free, local email checks: syntax and MX. These do NOT prove a mailbox exists.
Guessed patterns are for display only and are never saved as founder emails."""
import re
from urllib.parse import urlparse
import dns.exception
import dns.resolver

SYNTAX = re.compile(r"^[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}$")


def check_syntax(email: str) -> bool:
    return bool(SYNTAX.match(email or "")) and ".." not in email


def domain_of(value: str) -> str | None:
    """Domain from a website URL or an email address. Returns None when unknown."""
    if not value or value == "unknown":
        return None
    host = value.split("@")[-1] if "@" in value else (urlparse(value if "//" in value else "//" + value).hostname or "")
    host = host.lower().removeprefix("www.")
    return host if "." in host else None


def check_mx(domain: str, resolver: dns.resolver.Resolver | None = None) -> dict:
    """{'domain', 'has_mx', 'hosts', 'error'}. Falls back to an A record (implicit MX, RFC 5321)."""
    r = resolver or dns.resolver.Resolver()
    r.lifetime = 5
    out = {"domain": domain, "has_mx": False, "hosts": [], "error": None}
    try:
        out["hosts"] = sorted(str(x.exchange).rstrip(".") for x in r.resolve(domain, "MX"))
        out["has_mx"] = bool(out["hosts"])
    except dns.resolver.NoAnswer:
        try:
            r.resolve(domain, "A"); out["has_mx"] = True; out["hosts"] = [domain + " (A record)"]
        except dns.exception.DNSException as e:
            out["error"] = type(e).__name__
    except dns.exception.DNSException as e:
        out["error"] = type(e).__name__
    return out


def guess_patterns(first: str, last: str, domain: str) -> list[str]:
    """Common address formats. GUESSES only: label them as such, never store them as verified."""
    f, l = re.sub(r"[^a-z]", "", first.lower()), re.sub(r"[^a-z]", "", last.lower())
    if not (f and domain):
        return []
    pats = [f"{f}@{domain}"]
    if l:
        pats += [f"{f}.{l}@{domain}", f"{f}{l}@{domain}", f"{f[0]}{l}@{domain}", f"{f}.{l[0]}@{domain}"]
    return pats


def assess(email: str, resolver=None) -> dict:
    """Highest check passed. Never returns 'verified': that needs a mailbox-level check."""
    if not check_syntax(email):
        return {"email": email, "status": "invalid_syntax"}
    mx = check_mx(email.split("@")[1], resolver)
    return {"email": email, "status": "mx_ok" if mx["has_mx"] else "no_mx", "mx": mx}
