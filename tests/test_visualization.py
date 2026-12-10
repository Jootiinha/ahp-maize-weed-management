"""Every bar panel must export its numeric labels, including small multiples."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.container import BarContainer

from ahp_maize.visualization import figures


def test_all_bar_panels_have_visible_values(tmp_path, monkeypatch):
    captured = {}

    def capture(fig, path, **kwargs):
        if path.suffix == ".svg":
            captured[path.stem] = fig

    monkeypatch.setattr(plt.Figure, "savefig", capture)
    config = {
        "profile": "generic",
        "alternatives": ["Alpha", "Beta"],
        "criteria": ["Cost"],
        "participants": ["Researcher"],
        "indicators": [{"id": "S1", "name": "Price", "parent": 0, "unit": "BRL"}],
        "consistency_limit": 0.1,
    }
    result = {
        "criteria": [1.0],
        "global": [1.0],
        "priorities": [0.4, 0.6],
        "matrices": [{"cr": 0.0}],
    }
    figures(
        [result, result],
        [[np.ones((2, 2))]],
        np.array([[10.0, 20.0]]),
        {"criteria": [], "indicators": [], "participants": [{"priorities": [0.4, 0.6]}]},
        {},
        config,
        tmp_path,
        "pt-BR",
    )
    for name in ["performance", "individual_ranking", "final_ranking"]:
        fig = captured[name]
        FigureCanvasAgg(fig)
        fig.canvas.draw()
        bounds = fig.bbox
        for ax in fig.axes:
            if not ax.axison:
                continue
            bars = [c for c in ax.containers if isinstance(c, BarContainer)]
            annotations = [t for t in ax.texts if isinstance(t, plt.Annotation)]
            assert len(annotations) == sum(len(c) for c in bars), name
            for text in annotations:
                box = text.get_window_extent(fig.canvas.get_renderer())
                assert bounds.contains(box.x0, box.y0) and bounds.contains(box.x1, box.y1), name
