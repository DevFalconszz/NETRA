from dataclasses import FrozenInstanceError

import pytest

from app.core.module_catalog import MODULES, get_module


def test_catalog_is_unique_and_honest() -> None:
    assert len(MODULES) == 12
    assert len({module.id for module in MODULES}) == len(MODULES)
    assert all(module.implementation_status == "planned" and module.version is None for module in MODULES)
    assert all(module.dependencies == ("inventory",) for module in MODULES)


def test_lookup_and_immutable_descriptors() -> None:
    assert get_module("topology").name == "Topology"
    assert get_module("missing") is None
    with pytest.raises(FrozenInstanceError):
        MODULES[0].name = "outro"
