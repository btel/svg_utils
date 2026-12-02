import warnings

from svgutils import compose, templates, transform

SAMPLE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">\n'
    '  <rect id="box" x="10" y="10" width="20" height="20" />\n'
    "</svg>\n"
)


def test_moveby_applies_relative_translation_and_scale():
    fig = transform.fromstring(SAMPLE_SVG)
    box = fig.find_id("box")
    box.moveby(20, 30, scale_x=2, scale_y=3)
    assert box.root.get("transform") == "translate(20, 30) scale(2 3) "


def test_moveto_warns_deprecation_and_delegates_to_moveby():
    fig = transform.fromstring(SAMPLE_SVG)
    box = fig.find_id("box")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        box.moveto(15, 25, scale_x=1.5)

    assert len(caught) == 1
    assert issubclass(caught[0].category, DeprecationWarning)
    assert "moveby" in str(caught[0].message)
    assert box.root.get("transform") == "translate(15, 25) scale(1.5 1.5) "


def test_internal_callers_do_not_emit_deprecation_warning():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")

        fig = transform.fromstring(SAMPLE_SVG)
        fig.getroot().scale(2)

        text = compose.Text("hi").move(10, 20)
        assert "translate(10, 20)" in text.root.get("transform")

        layout = templates.VerticalLayout()
        layout.add_figure(transform.fromstring(SAMPLE_SVG))
        layout.add_figure(transform.fromstring(SAMPLE_SVG))
        layout._generate_layout()

        col_layout = templates.ColumnLayout(1)
        col_layout.add_figure(transform.fromstring(SAMPLE_SVG))
        col_layout.add_figure(transform.fromstring(SAMPLE_SVG))
        col_layout._generate_layout()

    deprecations = [w for w in caught if issubclass(w.category, DeprecationWarning)]
    assert deprecations == []
