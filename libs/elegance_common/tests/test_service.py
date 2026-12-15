import httpx
import pytest
import respx

from elegance_common.events import INTERNAL_HEADER
from elegance_common.service import DependencyUnavailable, InternalClient


@respx.mock
def test_internal_client_sends_token():
    route = respx.get("http://catalog/internal/x").mock(return_value=httpx.Response(200, json={"ok": 1}))
    r = InternalClient("http://catalog/", token="t0k").request("GET", "/internal/x")
    assert r.json() == {"ok": 1}
    assert route.calls[0].request.headers[INTERNAL_HEADER] == "t0k"


@respx.mock
def test_unreachable_dependency_is_a_typed_error():
    respx.get("http://catalog/internal/x").mock(side_effect=httpx.ConnectError("down"))
    with pytest.raises(DependencyUnavailable):
        InternalClient("http://catalog", token="t").request("GET", "/internal/x")
