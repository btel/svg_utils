import os
import tempfile

from svgutils import compose, transform


def test_getroot_preserves_style_attribute():
    svg_str = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'style="stroke:black" width="1000" height="1000">\n'
        '  <line style="fill:none" x1="900" x2="100" y1="100" y2="900" />\n'
        "</svg>\n"
    )
    fig = transform.fromstring(svg_str)
    group = fig.getroot()
    assert group.root.attrib["style"] == "stroke:black"


def test_getroot_preserves_class_and_style_attributes():
    svg_str = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'class="main" style="stroke:black;fill:none" width="100" height="50">\n'
        '  <circle cx="50" cy="25" r="10" />\n'
        "</svg>\n"
    )
    fig = transform.fromstring(svg_str)
    group = fig.getroot()
    assert group.root.attrib["class"] == "main"
    assert group.root.attrib["style"] == "stroke:black;fill:none"


def test_getroot_without_class_or_style():
    svg_str = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">\n'
        '  <circle cx="50" cy="25" r="10" />\n'
        "</svg>\n"
    )
    fig = transform.fromstring(svg_str)
    group = fig.getroot()
    assert "class" not in group.root.attrib
    assert "style" not in group.root.attrib


def test_compose_svg_preserves_root_style():
    svg_str = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'style="stroke:black" width="1000" height="1000">\n'
        '  <line style="fill:none" x1="900" x2="100" y1="100" y2="900" />\n'
        "</svg>\n"
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        svg_path = os.path.join(tmpdir, "input.svg")
        with open(svg_path, "w", encoding="utf-8") as fid:
            fid.write(svg_str)

        out = compose.Figure("16in", "16in", compose.SVG(svg_path)).tostr()
        assert b'style="stroke:black"' in out
