``compose`` -- easy figure composing
------------------------------------

``compose`` module is a wrapper on top of :py:mod:`svgutils.transform` that
simplifies composing SVG figures. Here is a short example of how a figure could
be constructed::

    Figure( "10cm", "5cm",
            SVG('svg_logo.svg').scale(0.2),
            Image(120, 120, 'lion.jpeg').move(120, 0)
          ).save('test.svg')

For figures with absolute dimensions, layout coordinates are in ``px`` even
when the output size is given in physical units. When an imported SVG has
absolute dimensions and a ``viewBox``, its viewport uses the width and height
reported by ``SVG.width`` and ``SVG.height``. You do not need to apply a
separate points-to-pixels scale to plots exported in ``pt``. The source
class and inline style are kept on this nested viewport, not on the group
used to move the panel. Indexing the imported ``SVG`` still accesses its
original children. Percentage-sized sources keep their previous group layout;
CSS overrides of the declared dimensions are not resolved by ``SVG.width``
and ``SVG.height``.

.. automodule:: svgutils.compose
   :members:
