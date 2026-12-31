import aiohttp

from models import Product

CATALOG_URL = "https://dummyjson.com/products"
CATALOG_PARAMS: dict[str, str] = {
    "limit": "0",
    "select": "id,title,category",
}


def parse_catalog_payload(payload: object) -> dict[int, Product]:
    if not isinstance(payload, dict):
        raise TypeError("Catalog payload must be a JSON object")
    raw_products = payload.get("products")
    if not isinstance(raw_products, list):
        raise TypeError("Catalog payload must contain a 'products' list")

    catalog: dict[int, Product] = {}
    for item in raw_products:
        if not isinstance(item, dict):
            continue
        product_id = item.get("id")
        title = item.get("title")
        category = item.get("category")
        if (
            isinstance(product_id, bool)
            or not isinstance(product_id, int)
            or product_id <= 0
            or not isinstance(title, str)
            or not isinstance(category, str)
        ):
            continue
        catalog[product_id] = Product(id=product_id, title=title, category=category)
    return catalog


async def fetch_catalog(
    url: str = CATALOG_URL,
    params: dict[str, str] | None = None,
) -> dict[int, Product]:
    query = CATALOG_PARAMS if params is None else params
    timeout = aiohttp.ClientTimeout(total=30)
    async with (
        aiohttp.ClientSession(timeout=timeout) as session,
        session.get(url, params=query) as response,
    ):
        response.raise_for_status()
        payload: object = await response.json()
    return parse_catalog_payload(payload)
