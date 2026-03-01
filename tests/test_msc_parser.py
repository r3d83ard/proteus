import pytest

from cnc_tool_manager.parsers import ParserBlockedError
from cnc_tool_manager.parsers.msc import MscParser


def test_msc_parser_extracts_core_fields() -> None:
    html = """
    <html>
      <head>
        <title>Carbide End Mill</title>
        <script type="application/ld+json">
          {"@type":"Product","name":"Carbide End Mill","sku":"09137639","mpn":"YG-1234"}
        </script>
      </head>
      <body>
        <h1>Carbide End Mill</h1>
        <table>
          <tr><th>Length of Cut</th><td>0.625 in</td></tr>
          <tr><th>Overall Length</th><td>2.500 in</td></tr>
          <tr><th>Number of Flutes</th><td>4</td></tr>
          <tr><th>Helix Angle</th><td>35 deg</td></tr>
        </table>
      </body>
    </html>
    """
    tool = MscParser().parse(html, "https://www.mscdirect.com/product/details/09137639")

    assert tool.vendor == "msc"
    assert tool.part_number == "09137639"
    assert tool.manufacturer_part_number == "YG-1234"
    assert tool.loc == "0.625 in"
    assert tool.oal == "2.500 in"
    assert tool.flute_count == "4"
    assert tool.angle and "Helix Angle" in tool.angle


def test_msc_parser_raises_when_blocked() -> None:
    blocked_html = "<html><body>Request unsuccessful. Incapsula incident ID: 123456</body></html>"
    with pytest.raises(ParserBlockedError):
        MscParser().parse(blocked_html, "https://www.mscdirect.com/product/details/09137639")
