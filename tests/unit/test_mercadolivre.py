import httpx
import pytest
import respx

from sentinela.prices.mercadolivre import (
    API_BASE,
    MercadoLivreClient,
    PriceFetchError,
    parse_item_id,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("https://produto.mercadolivre.com.br/MLB-1234567890-celular-_JM", "MLB1234567890"),
        ("https://www.mercadolivre.com.br/p/MLB19615316", "MLB19615316"),
        ("mlb987654321", "MLB987654321"),
    ],
)
def test_parse_item_id(text: str, expected: str) -> None:
    assert parse_item_id(text) == expected


def test_parse_item_id_invalido() -> None:
    with pytest.raises(ValueError):
        parse_item_id("https://example.com/produto")


@respx.mock
async def test_fetch_ok() -> None:
    respx.get(f"{API_BASE}/items/MLB123456").mock(
        return_value=httpx.Response(200, json={"title": "Fone", "price": 199.9})
    )
    async with httpx.AsyncClient() as http:
        quote = await MercadoLivreClient(http).fetch("MLB-123456")
    assert quote.price == 199.9
    assert quote.title == "Fone"


@respx.mock
async def test_fetch_envia_token() -> None:
    route = respx.get(f"{API_BASE}/items/MLB123456").mock(
        return_value=httpx.Response(200, json={"title": "X", "price": 1})
    )
    async with httpx.AsyncClient() as http:
        await MercadoLivreClient(http, access_token="abc").fetch("MLB123456")
    assert route.calls[0].request.headers["Authorization"] == "Bearer abc"


@respx.mock
async def test_fetch_erro_http() -> None:
    respx.get(f"{API_BASE}/items/MLB123456").mock(return_value=httpx.Response(403))
    async with httpx.AsyncClient() as http:
        with pytest.raises(PriceFetchError, match="403"):
            await MercadoLivreClient(http).fetch("MLB123456")
