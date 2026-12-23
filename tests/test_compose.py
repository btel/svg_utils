import codecs
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from lxml import etree
from nose.tools import assert_almost_equal, ok_

import svgutils.compose as sc
from svgutils.compose import *
from svgutils.transform import SVG, XLINK


def test_embedded_svg():
    svg = sc.SVG("examples/files/svg_logo.svg")
    fig = sc.Figure("5cm", "5cm", svg)
    poly = fig.root.find(".//{}polygon".format(SVG))

    ok_(poly.get("id") == "V")

    ok_(svg.height is None)
    ok_(svg.width is None)


def test_embedded_svg_keeps_absolute_viewport():
    # A non-zero viewBox and non-default alignment cannot be fixed by a
    # points-to-pixels scale on the artwork alone.
    source = """<svg xmlns="http://www.w3.org/2000/svg" width="32pt" height="16pt"
        viewBox="5 10 20 20" preserveAspectRatio="xMaxYMin meet">
        <rect id="plot" x="5" y="10" width="20" height="20"/></svg>"""
    with TemporaryDirectory() as directory:
        path = Path(directory) / "plot.svg"
        path.write_text(source)
        for fix_mpl, size in [(False, (40, 20)), (True, (32, 16))]:
            plot = sc.SVG(str(path), fix_mpl=fix_mpl).move(3, 7)
            fig = sc.Figure(80, 60, plot)
            rect = fig.root.find(".//" + SVG + "rect")
            assert plot[0].root is rect
            assert plot.find_id("plot").root is rect
            viewport = fig.root.find(".//" + SVG + "svg")
            assert viewport is not None
            assert viewport.get("viewBox") == "5 10 20 20"
            assert viewport.get("preserveAspectRatio") == "xMaxYMin meet"
            assert Unit(viewport.get("width")).to("px").value == plot.width == size[0]
            assert Unit(viewport.get("height")).to("px").value == plot.height == size[1]


def test_source_class_and_inline_style_stay_with_the_artwork():
    source = """<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"
        viewBox="0 0 40 20" class="design" style="overflow: visible">
        <style>.design > rect { fill: red; }</style><rect id="bar" width="40" height="40"/></svg>"""
    with TemporaryDirectory() as directory:
        path = Path(directory) / "styled.svg"
        path.write_text(source)
        plot = sc.SVG(str(path))
        bar = plot.find_id("bar").root
        viewport = bar.getparent()
        assert viewport.get("class") == "design"
        assert viewport.get("style") == "overflow: visible"
        assert bar is plot[1].root
        assert plot.root.get("class") is None
        assert plot.root.get("style") is None


def test_embedded_svg_without_absolute_viewport_keeps_original_group():
    sections = [
        ('width="32pt" height="16pt"', (40, 20)),
        ('width="100%" height="16pt" viewBox="5 10 20 20"', (None, 20)),
        ('width="32pt" height="100%" viewBox="5 10 20 20"', (40, None)),
    ]
    with TemporaryDirectory() as directory:
        path = Path(directory) / "plot.svg"
        for attributes, size in sections:
            path.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" class="plot" {}>'
                '<rect id="bar" x="5" y="10" width="20" height="20"/></svg>'.format(
                    attributes
                )
            )
            plot = sc.SVG(str(path))
            assert (plot.width, plot.height) == size
            assert plot.root.tag == SVG + "g"
            assert plot.root.get("class") == "plot"
            assert plot.root.find(SVG + "svg") is None
            assert (
                plot.root.find(SVG + "rect") is plot[0].root is plot.find_id("bar").root
            )


def test_composed_file_and_string_use_pixel_layout_coordinates():
    # The canvas retains its requested physical size, but placements and
    # imported SVG widths are already expressed in the library's px units.
    fig = sc.Figure("72pt", "25.4mm", sc.Text("plot").move(45, 45))
    with TemporaryDirectory() as directory:
        path = Path(directory) / "panel.svg"
        fig.save(str(path))
        for data in (path.read_bytes(), fig.tostr()):
            canvas = etree.fromstring(data)
            assert (canvas.get("width"), canvas.get("height")) == ("72.0pt", "25.4mm")
            assert list(map(float, canvas.get("viewBox").split())) == [0, 0, 90, 90]


def test_composed_relative_canvas_keeps_its_user_units():
    # Font-relative sizes cannot be turned into absolute px here.
    canvas = etree.fromstring(sc.Figure("12em", "6em").tostr())
    assert canvas.get("viewBox") == "0 0 12.0 6.0"
    assert (canvas.get("width"), canvas.get("height")) == ("12.0em", "6.0em")


def test_embedded_image():
    lion_jpg_md5 = "f4a7c2a05f2acefa50cbd75a32d2733c"

    fig = Figure("5cm", "5cm", Image(120, 120, "examples/files/lion.jpeg"))
    image = fig.root.find(SVG + "image")
    image_data = image.attrib[XLINK + "href"]
    image_data = image_data.replace("data:image/jpeg;base64,", "").encode("ascii")
    base64 = codecs.decode(image_data, "base64")
    md5 = hashlib.md5(base64).hexdigest()

    ok_(lion_jpg_md5 == md5)


def test_text():

    fig = Figure("5cm", "5cm", Text("lion"))
    txt = fig.root.find(SVG + "text")

    ok_(txt.text == "lion")


def test_no_unit():
    """no unit defaults to px"""

    no_unit = Unit(10)
    assert no_unit.unit == "px"
    assert no_unit.value == 10.0


def test_units():
    """test unit parsing"""

    length = Unit("10cm")
    assert length.unit == "cm"
    assert length.value == 10

    length = Unit("10.5cm")
    assert length.unit == "cm"
    assert length.value == 10.5


def test_unit_div():
    """test divding a number with unit by a number"""

    length = Unit("10cm")
    shorter_length = length / 2
    assert length.unit == "cm"
    assert_almost_equal(shorter_length.value, 5)

    shorter_length = length / 2.0
    assert length.unit == "cm"
    assert_almost_equal(shorter_length.value, 5.0)
