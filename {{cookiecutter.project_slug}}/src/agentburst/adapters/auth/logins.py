"""Which ways of signing in are on. Any number of them work side by side: each request brings one credential."""

from __future__ import annotations

from agentburst.adapters.auth.basic import BasicAuthenticator
from agentburst.application.ports import Authenticator
from agentburst.config.settings import AuthSettings
from agentburst.domain.errors import Unauthorized
from agentburst.domain.models import Principal


class Logins:
    def __init__(self, s: AuthSettings) -> None:
        self.basic: BasicAuthenticator | None = BasicAuthenticator(s.basic) if "basic" in s.methods else None
        self._signed = list[tuple[str | None, Authenticator]]()
        self._opaque: Authenticator | None = None
        #% if cookiecutter.jwt_auth
        from agentburst.adapters.auth.jwt import JwtAuthenticator, OidcAuthenticator
        from agentburst.adapters.auth.oauth2 import OAuth2Authenticator

        if "jwt" in s.methods:
            self._signed.append((s.jwt.issuer, JwtAuthenticator(s.jwt)))
        if "oidc" in s.methods:
            self._signed.append((s.oidc.issuer, OidcAuthenticator(s.oidc)))
        if "oauth2" in s.methods:
            self._opaque = OAuth2Authenticator(s.oauth2)
        #% endif

    async def bearer(self, token: str) -> Principal:
        refused = Unauthorized("the access token is not valid")
        #% if cookiecutter.jwt_auth
        import jwt

        try:  # read without trust, only to find who should check it
            issuer = jwt.decode(token, options={"verify_signature": False}).get("iss")
        except jwt.PyJWTError:
            issuer = None
        else:
            for name, one in self._signed:
                if name in (None, issuer):
                    try:
                        return await one.authenticate(token)
                    except Unauthorized as e:
                        refused = e
        #% endif
        if self._opaque:
            return await self._opaque.authenticate(token)
        raise refused

    async def close(self) -> None:
        for one in (self.basic, self._opaque, *(x for _, x in self._signed)):
            if one:
                await one.close()
