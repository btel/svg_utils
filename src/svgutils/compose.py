#!/usr/bin/env python3
# coding=utf-8
"""SVG definitions designed for easy SVG composing

Features:
    * allow for wildcard import
    * defines a mini language for SVG composing
    * short but readable names
    * easy nesting
    * method chaining
    * no boilerplate code (reading files, extracting objects from svg,
                           transversing XML tree)
    * universal methods applicable to all element types
    * don't have to learn python
"""

import os

from svgutils import transform as _transform
from svgutils.common import Unit

CONFIG = {
    "svg.file_path": ".",
    "figure.save_path": ".",
    "image.file_path": ".",
    "text.position": (0, 0),
    "text.size": 8,
    "text.weight": "normal",
    "text.font": "Verdana",
}


class Element(_transform.FigureElement):
    """Base class for new SVG elements."""

    def rotate(self, angle, x=0, y=0):
        """Rotate element by given angle around given pivot.

        Parameters
        ----------
        angle : float
            rotation angle in degrees
        x, y : float
            pivot coordinates in user coordinate system (defaults to top-left
            corner of the figure)
        """
        super(Element, self).rotate(angle, x, y)
        return self

    def move(self, x, y):
        """Move the element by x, y.

        Parameters
        ----------
        x,y : int, str
           amount of horizontal and vertical shift

        Notes
        -----
        The x, y can be given with a unit (for example, "3px",  "5cm"). If no
        unit is given the user unit is assumed ("px"). In SVG all units are
        defined in relation to the user unit [1]_.

        .. [1] W3C SVG specification:
           https://www.w3.org/TR/SVG/coords.html#Units
        """
        self.moveto(x, y)
        return self

    def find_id(self, element_id):
        """Find a single element with the given ID.

        Parameters
        ----------
        element_id : str
            ID of the element to find

        Returns
        -------
        found element
        """
        element = _transform.FigureElement.find_id(self, element_id)
        return Element(element.root)

    def find_ids(self, element_ids):
        """Find elements with given IDs.

        Parameters
        ----------
        element_ids : list of strings
            list of IDs to find

        Returns
        -------
        a new `Panel` object which contains all the found elements.
        """
        elements = [_transform.FigureElement.find_id(self, eid) for eid in element_ids]
        return Panel(*elements)


class SVG(Element):
    """SVG from file.

    Parameters
    ----------
    fname : str
       full path to the file
    fix_mpl : bool
        replace pt units with px units to fix files created with matplotlib
    """

    def __init__(self, fname=None, fix_mpl=False):
        if fname:
            fname = os.path.join(CONFIG["svg.file_path"], fname)
            svg = _transform.fromfile(fname)
            if fix_mpl:
                w, h = svg.get_size()
                svg.set_size((w.replace("pt", ""), h.replace("pt", "")))

            # if height/width is in % units, we can't store the absolute values
            if svg.width.endswith("%"):
                self._width = None
            else:
                self._width = Unit(svg.width).to("px")
            if svg.height.endswith("%"):
                self._height = None
            else:
                self._height = Unit(svg.height).to("px")

            group = svg.getroot().root
            if (
                svg.root.get("viewBox") is not None
                and self.width is not None
                and self.height is not None
            ):
                # A group has no viewport. Keep one for the renderer to apply
                # the viewBox origin, scale and preserveAspectRatio itself.
                viewport = svg.root.makeelement(
                    _transform.SVG + "svg",
                    width=str(self._width),
                    height=str(self._height),
                    viewBox=svg.root.get("viewBox"),
                )
                # Keep source selectors (e.g. .plot > rect) on the direct
                # parent, without applying inherited properties twice.
                viewport.attrib.update(group.attrib)
                group.attrib.clear()
                for key in ("preserveAspectRatio", "overflow", "style"):
                    if key in svg.root.attrib:
                        viewport.set(key, svg.root.get(key))
                viewport.extend(group[:])
                group.append(viewport)
                self._viewport = viewport
            super(SVG, self).__init__(group)

    def __getitem__(self, i):
        # Still expose the source children, not the generated viewport.
        return _transform.FigureElement(getattr(self, "_viewport", self.root)[i])

    @property
    def width(self):
        """Get width of the svg file in px"""
        if self._width:
            return self._width.value

    @property
    def height(self):
        """Get height of the svg file in px"""
        if self._height:
            return self._height.value


class MplFigure(SVG):
    """Matplotlib figure

    Parameters
    ----------
    fig : matplotlib Figure instance
        instance of Figure to be converted
    kws :
        keyword arguments passed to matplotlib's savefig method
    """

    def __init__(self, fig, **kws):
        svg = _transform.from_mpl(fig, savefig_kw=kws)
        self.root = svg.getroot().root


class Image(Element):
    """Raster or vector image

    Parameters
    ----------
    width : float
    height : float
        image dimensions
    fname : str
        full path to the file
    """

    def __init__(self, width, height, fname):
        fname = os.path.join(CONFIG["image.file_path"], fname)
        _, fmt = os.path.splitext(fname)
        fmt = fmt.lower()[1:]
        with open(fname, "rb") as fid:
            img = _transform.ImageElement(fid, width, height, fmt)
        self.root = img.root


class Text(Element):
    """Text element.

    Parameters
    ----------
    text : str
       content
    x, y : float or str
       Text position. If unit is not given it will assume user units (px).
    size : float, optional
       Font size.
    weight : str, optional
       Font weight. It can be one of: normal, bold, bolder or lighter.
    font : str, optional
       Font family.
    """

    def __init__(self, text, x=None, y=None, **kwargs):
        params = {
            "size": CONFIG["text.size"],
            "weight": CONFIG["text.weight"],
            "font": CONFIG["text.font"],
        }
        if x is None or y is None:
            x, y = CONFIG["text.position"]
        params.update(kwargs)
        element = _transform.TextElement(x, y, text, **params)
        Element.__init__(self, element.root)


class Panel(Element):
    """Figure panel.

    Panel is a group of elements that can be transformed together. Usually
    it relates to a labeled figure panel.

    Parameters
    ----------
    svgelements : objects deriving from Element class
        one or more elements that compose the panel

    Notes
    -----
    The grouped elements need to be properly arranged in scale and position.
    """

    def __init__(self, *svgelements):
        element = _transform.GroupElement(svgelements)
        Element.__init__(self, element.root)

    def __iter__(self):
        elements = self.root.getchildren()
        return (Element(el) for el in elements)


class Line(Element):
    """Line element connecting given points.

    Parameters
    ----------
    points : sequence of tuples
        List of point x,y coordinates.
    width : float, optional
        Line width.
    color : str, optional
        Line color. Any of the HTML/CSS color definitions are allowed.
    """

    def __init__(self, points, width=1, color="black"):
        element = _transform.LineElement(points, width=width, color=color)
        Element.__init__(self, element.root)


class Grid(Element):
    """Line grid with coordinate labels to facilitate placement of new
    elements.

    Parameters
    ----------
    dx : float
       Spacing between the vertical lines.
    dy : float
       Spacing between horizontal lines.
    size : float or str
       Font size of the labels.

    Notes
    -----
    This element is mainly useful for manual placement of the elements.
    """

    def __init__(self, dx, dy, size=8):
        self.size = size
        lines = self._gen_grid(dx, dy)
        element = _transform.GroupElement(lines)
        Element.__init__(self, element.root)

    def _gen_grid(self, dx, dy, width=0.5):
        xmax, ymax = 1000, 1000
        x, y = 0, 0
        lines = []
        txt = []
        while x < xmax:
            lines.append(_transform.LineElement([(x, 0), (x, ymax)], width=width))
            txt.append(_transform.TextElement(x, dy / 2, str(x), size=self.size))
            x += dx
        while y < ymax:
            lines.append(_transform.LineElement([(0, y), (xmax, y)], width=width))
            txt.append(_transform.TextElement(0, y, str(y), size=self.size))
            y += dy
        return lines + txt


class Figure(Panel):
    """Main figure class.

    This should be always the top class of all the generated SVG figures.

    Parameters
    ----------
    width, height : float or str
        Figure size. If unit is not given, user units (px) are assumed.
    """

    def __init__(self, width, height, *svgelements):
        Panel.__init__(self, *svgelements)
        self.width = Unit(width)
        self.height = Unit(height)

    def _svg_figure(self):
        # Layout uses px user units; keep the physical dimensions separately.
        size = (self.width, self.height)
        viewport = size
        if all(length.unit in Unit.per_inch for length in size):
            viewport = [
                length if length.unit == "px" else length.to("px") for length in size
            ]
        element = _transform.SVGFigure(*viewport)
        element.set_size(tuple(str(length) for length in size))
        element.append(self)
        return element

    def save(self, fname):
        """Save figure to SVG file.

        Parameters
        ----------
        fname : str
            Full path to file.
        """
        self._svg_figure().save(os.path.join(CONFIG["figure.save_path"], fname))

    def tostr(self):
        """Export SVG as a string"""
        return self._svg_figure().to_str()

    def _repr_svg_(self):
        return self.tostr().decode("ascii")

    def tile(self, ncols, nrows):
        """Automatically tile the panels of the figure.

        This will re-arranged all elements of the figure (first in the
        hierarchy) so that they will uniformly cover the figure area.

        Parameters
        ----------
        ncols, nrows : type
            The number of columns and rows to arrange the elements into.


        Notes
        -----
        ncols * nrows must be larger or equal to number of
        elements, otherwise some elements will go outside the figure borders.
        """
        dx = (self.width / ncols).to("px").value
        dy = (self.height / nrows).to("px").value
        ix, iy = 0, 0
        for el in self:
            el.move(dx * ix, dy * iy)
            ix += 1
            if ix >= ncols:
                ix = 0
                iy += 1
            if iy > nrows:
                break
        return self
