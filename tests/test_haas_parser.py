from cnc_tool_manager.parsers.haas import HaasParser


def test_haas_parser_extracts_core_fields() -> None:
    html = """
    <html>
      <head><title>Mini End Mill | Haas Tooling</title></head>
      <body>
        <h1>Mini End Mill</h1>
        <p>Part # 03-0056</p>
        <h2>Technical specifications</h2>
        <div>Length of Cut [LOC]</div><div>0.0100 in</div>
        <div>Overall Length [OAL]</div><div>1.5000 in</div>
        <div>Flutes</div><div>2</div>
        <div>Helix Angle</div><div>30 deg</div>
      </body>
    </html>
    """
    tool = HaasParser().parse(html, "https://www.haastooling.com/p/03-0056")

    assert tool.vendor == "haas"
    assert tool.part_number == "03-0056"
    assert tool.loc == "0.0100 in"
    assert tool.oal == "1.5000 in"
    assert tool.flute_count == "2"
    assert tool.angle and "Helix Angle" in tool.angle
