"""
Stratified sampling via the inverse cumulative distribution function (quantile function).

For a continuous distribution with CDF F, taking x_i = F^{-1}(i/N) for i = 1, ..., N
places one sample in each strip of probability mass 1/N: the CDF rises from 0 to 1
as x increases, and each x_i is the point where F first reaches i/N.
"""

from __future__ import annotations

from typing import Any, Callable, Union

import numpy as np

__all__ = ["stratified_quantile_samples"]


def stratified_quantile_samples(
    n: int,
    ppf: Union[Callable[[np.ndarray], np.ndarray], Any],
    *,
    finite_last_quantile: bool = False,
) -> np.ndarray:
    """
    Return N samples evenly spaced in probability mass: quantiles i/N for i = 1, ..., N.

    Equivalently: while integrating / traversing the CDF from 0 toward 1, each time
    the cumulative probability crosses a boundary at i/N, record the x where that
    occurs — that x is F^{-1}(i/N).

    Parameters
    ----------
    n :
        Number of samples (e.g. 100 → boundaries at 0.01, 0.02, …, 1.0).
    ppf :
        Inverse CDF (percent-point function), callable on array of quantiles in (0, 1],
        e.g. ``scipy.stats.norm(loc=0, scale=1).ppf``. You may also pass a frozen
        ``scipy.stats`` distribution object that has a ``.ppf`` method.
    finite_last_quantile :
        If True, replace the last quantile ``1.0`` with the largest float ``< 1`` so
        ``ppf`` stays finite (e.g. Gaussian ``ppf(1)`` is infinite).

    Returns
    -------
    ndarray of shape (n,), dtype float, sorted ascending when ppf is strictly increasing.

    Raises
    ------
    ValueError
        If n < 1.
    """
    if n < 1:
        raise ValueError("n must be at least 1")

    if hasattr(ppf, "ppf"):
        ppf_fn = ppf.ppf
    else:
        ppf_fn = ppf

    quantiles = np.arange(1, n + 1, dtype=np.float64) / n
    if finite_last_quantile:
        quantiles[-1] = np.nextafter(1.0, 0.0)
    out = ppf_fn(quantiles)
    return np.asarray(out, dtype=np.float64)
