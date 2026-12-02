import os
import subprocess
import sys
import tempfile

from svgutils import compose, transform


def test_fromfile_reads_utf8_with_bom():
    svg_content = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">\n'
        '  <text id="label" x="10" y="20">μm α é</text>\n'
        "</svg>\n"
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        svg_path = os.path.join(tmpdir, "utf8_bom.svg")
        with open(svg_path, "wb") as fid:
            fid.write(b"\xef\xbb\xbf" + svg_content.encode("utf-8"))

        fig = transform.fromfile(svg_path)
        assert fig.find_id("label").root.text == "μm α é"


def test_fromfile_reads_declared_non_utf8_encoding():
    svg_content = (
        '<?xml version="1.0" encoding="iso-8859-1"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">\n'
        '  <text id="label" x="10" y="20">café</text>\n'
        "</svg>\n"
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        svg_path = os.path.join(tmpdir, "latin1.svg")
        with open(svg_path, "wb") as fid:
            fid.write(svg_content.encode("iso-8859-1"))

        fig = transform.fromfile(svg_path)
        assert fig.find_id("label").root.text == "café"


def test_fromfile_reads_utf8_under_non_utf8_locale():
    svg_content = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">\n'
        '  <text id="label" x="10" y="20">μm α é</text>\n'
        "</svg>\n"
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        svg_path = os.path.join(tmpdir, "utf8.svg")
        with open(svg_path, "wb") as fid:
            fid.write(svg_content.encode("utf-8"))

        env = os.environ.copy()
        env["PYTHONUTF8"] = "0"
        env["LC_ALL"] = "C"
        env["LANG"] = "C"
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys; from svgutils import transform; "
                    "fig = transform.fromfile(sys.argv[1]); "
                    "assert fig.find_id('label').root.text == '\\u03bcm \\u03b1 \\xe9'"
                ),
                svg_path,
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        assert proc.returncode == 0, proc.stderr


def test_compose_svg_reads_utf8_with_bom():
    svg_content = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">\n'
        '  <text id="label" x="10" y="20">ΔT (°C)</text>\n'
        "</svg>\n"
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        svg_path = os.path.join(tmpdir, "utf8_compose.svg")
        with open(svg_path, "wb") as fid:
            fid.write(b"\xef\xbb\xbf" + svg_content.encode("utf-8"))

        svg = compose.SVG(svg_path)
        assert svg.find_id("label").root.text == "ΔT (°C)"
