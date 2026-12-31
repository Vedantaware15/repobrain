"""Keep Python Ask evidence aligned with AST physical source lines."""

from pathlib import Path

import pytest
from repobrain_engine.hub import ask_retrieval


@pytest.fixture(params=["\n", "\r\n", "\r"])
def newline(request: pytest.FixtureRequest) -> str:
    return request.param


@pytest.fixture(params=[" ", "\f", "\u2028", "\x0b"])
def source_lines(request: pytest.FixtureRequest) -> list[str]:
    separator = request.param
    return [
        f"# note{separator}before definition",
        "def orbit_flux(value):",
        f"    # note{separator}inside definition",
        "    return value",
        "# An illustrative call: orbit_flux(0)",
        "result = orbit_flux(1) + orbit_flux(2)",
        "other = orbit_flux(3)",
    ]


@pytest.fixture
def sample(tmp_path: Path, newline: str, source_lines: list[str]) -> Path:
    source = tmp_path / "sample.py"
    source.write_bytes(newline.join(source_lines).encode("utf-8"))
    return source


def test_standalone_call_sites_preserve_physical_lines(tmp_path: Path, sample: Path) -> None:
    expected = ["sample.py:6: result = orbit_flux(1) + orbit_flux(2)"]
    assert ask_retrieval._find_call_sites(tmp_path, "orbit_flux", limit=1) == expected
    assert ask_retrieval._find_call_sites(tmp_path, "orbit_flux", limit=2) == [
        *expected, "sample.py:7: other = orbit_flux(3)",
    ]


def test_ask_definitions_and_call_sites_preserve_physical_lines(
    tmp_path: Path, sample: Path, source_lines: list[str],
) -> None:
    expected = ["sample.py:6: result = orbit_flux(1) + orbit_flux(2)"]
    sites = ask_retrieval._CallSites(["orbit_flux"], limit=1)
    defs = ask_retrieval._find_function_defs(
        tmp_path, ["orbit_flux"], files=[sample], sites=sites,
    )
    assert sites.calls["orbit_flux"] == expected
    assert len(defs) == 1
    assert (defs[0]["start"], defs[0]["end"]) == (2, 4)
    assert defs[0]["snippet"] == "\n".join(source_lines[1:4])
