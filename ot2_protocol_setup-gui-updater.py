"""Embed the current protocol into the protocol setup GUI (ot2_protocol_setup-gui.html).

Run this after editing the protocol so the setup GUI uses the latest version:

    python ot2_protocol_setup-gui-updater.py                      # embeds ot2_protocol_base-code.py
    python ot2_protocol_setup-gui-updater.py path/to/protocol.py  # embeds another protocol
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HTML = HERE / "ot2_protocol_setup-gui.html"
DEFAULT_PROTOCOL = HERE / "ot2_protocol_base-code.py"

BEGIN = "<!-- BEGIN PROTOCOL TEMPLATE -->"
END = "<!-- END PROTOCOL TEMPLATE -->"


def main() -> None:
    protocol_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROTOCOL
    protocol = protocol_path.read_text(encoding="utf-8")

    if not re.search(r'ANTIBODY_STOCKS_CSV\s*=\s*"""[\s\S]*?"""', protocol):
        sys.exit(f'{protocol_path} has no ANTIBODY_STOCKS_CSV = """...""" block')
    if re.search(r"</script", protocol, re.IGNORECASE):
        sys.exit(f"{protocol_path} contains '</script', which can't be embedded in the HTML")

    html = HTML.read_text(encoding="utf-8")
    start, end = html.index(BEGIN) + len(BEGIN), html.index(END)
    block = f'\n<script type="text/plain" id="protocol-template">\n{protocol}</script>\n'
    HTML.write_text(html[:start] + block + html[end:], encoding="utf-8")
    print(f"Embedded {protocol_path.name} into {HTML.name}")


if __name__ == "__main__":
    main()
