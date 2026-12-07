import dns.resolver
from app.services import email_checks as ec


class FakeAnswer:
    def __init__(self, host): self.exchange = host


class FakeResolver:
    def __init__(self, mx=None, a=False, exc=None): self.mx, self.a, self.exc, self.lifetime = mx, a, exc, 0
    def resolve(self, domain, rtype):
        if self.exc: raise self.exc
        if rtype == "MX":
            if self.mx: return [FakeAnswer(h) for h in self.mx]
            raise dns.resolver.NoAnswer()
        if self.a: return ["1.2.3.4"]
        raise dns.resolver.NoAnswer()


def test_syntax():
    assert ec.check_syntax("jane.doe@example.com") and ec.check_syntax("a+b@sub.example.co.in")
    for bad in ["", "no-at.com", "a@b", "a@@b.com", "a b@c.com", "a..b@c.com", "@x.com"]:
        assert not ec.check_syntax(bad), bad


def test_domain_of():
    assert ec.domain_of("https://www.clueso.io/about") == "clueso.io"
    assert ec.domain_of("founder@Example.com") == "example.com"
    assert ec.domain_of("unknown") is None and ec.domain_of("") is None


def test_mx_paths():
    assert ec.check_mx("x.com", FakeResolver(mx=["mx1.x.com."]))["hosts"] == ["mx1.x.com"]
    assert ec.check_mx("x.com", FakeResolver(a=True))["has_mx"] is True          # implicit MX
    assert ec.check_mx("x.com", FakeResolver())["has_mx"] is False
    r = ec.check_mx("x.com", FakeResolver(exc=dns.resolver.NXDOMAIN()))
    assert r["has_mx"] is False and r["error"] == "NXDOMAIN"


def test_assess_never_claims_verified():
    assert ec.assess("bad", FakeResolver())["status"] == "invalid_syntax"
    assert ec.assess("a@x.com", FakeResolver(mx=["m."]))["status"] == "mx_ok"
    assert ec.assess("a@x.com", FakeResolver())["status"] == "no_mx"


def test_guesses_are_patterns_only():
    g = ec.guess_patterns("Jane", "Doe", "x.com")
    assert "jane.doe@x.com" in g and "jdoe@x.com" in g
    assert ec.guess_patterns("", "Doe", "x.com") == [] and ec.guess_patterns("Jane", "D", "")  == []
