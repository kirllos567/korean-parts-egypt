"""Extension points for services that are NOT connected yet.

Implement these protocols and register the object in app.extensions to plug in a
licensed EPC catalogue or a courier. Nothing here calls an external service.
"""
from typing import Protocol


class CatalogProvider(Protocol):
    def decode_vin(self, vin: str) -> dict | None: ...
    def lookup_part(self, oem_number: str) -> list[dict]: ...


class ShippingProvider(Protocol):
    def quote(self, governorate_code: str, items: list[dict]) -> float | None: ...
    def create_shipment(self, order: dict) -> dict: ...


# Until a provider is registered: VIN requests are verified by an admin, shipping
# fees come from the governorate table and tracking numbers are typed in by staff.
