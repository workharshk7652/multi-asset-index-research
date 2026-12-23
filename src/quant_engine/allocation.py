"""Long-only allocations. Inputs use annual arithmetic means and covariance."""

import numpy as np
from scipy.optimize import minimize, least_squares


def covariance(daily, shrink=0):
    """Shrink sample cross-covariances towards zero, retaining variances."""
    x = np.asarray(daily, dtype=float)
    if (x.ndim != 2 or len(x) < 2 or not np.isfinite(x).all()
            or not 0 <= shrink <= 1):
        raise ValueError("Check daily observations and shrinkage")
    centered = x - x.mean(axis=0)
    sample = centered.T @ centered * (252 / (len(x) - 1))
    return (1-shrink)*sample + shrink*np.diag(sample.diagonal())


def _matrix(cov):
    c = np.asarray(cov, dtype=float)
    if (c.ndim != 2 or not len(c) or c.shape[0] != c.shape[1]
            or not np.isfinite(c).all() or not np.allclose(c, c.T)
            or np.linalg.eigvalsh(c)[0] < -1e-12):
        raise ValueError("Expected positive semidefinite covariance")
    return c


def minimum_variance(cov, means=None, floor=None):
    """Minimize half the variance, optionally requiring a return floor."""
    c = _matrix(cov)
    n = len(c)
    initial = np.full(n, 1/n)
    constraints = [{"type": "eq", "fun": lambda w: w.sum()-1, "jac": lambda w: np.ones(n)}]
    if floor is not None:
        m = np.asarray(means, dtype=float)
        if (m.shape != (n,) or not np.isfinite(m).all()
                or not np.isfinite(floor) or floor > m.max()):
            raise ValueError("Invalid or infeasible return floor")
        if initial @ m < floor:
            initial = np.eye(n)[m.argmax()]
        constraints.append({"type": "ineq", "fun": lambda w: w @ m - floor, "jac": lambda w: m})
    result = minimize(lambda w: .5*w @ c @ w, initial, jac=lambda w: c @ w,
                      method="SLSQP", bounds=[(0, 1)]*n, constraints=constraints,
                      options={"ftol": 1e-13, "maxiter": 500})
    if not result.success:
        raise ArithmeticError(result.message)
    w = result.x / result.x.sum()
    if floor is not None and w @ m < floor - 1e-8:
        raise ArithmeticError("Missed return floor")
    return w


def markowitz(cov, means):
    """Target halfway between minimum-variance and highest estimated mean."""
    base = minimum_variance(cov)
    floor = .5 * (base @ means + np.max(means))
    return minimum_variance(cov, means, floor)


def contributions(weights, cov):
    """Volatility gradient and Euler contributions in annual volatility units."""
    c = _matrix(cov)
    w = np.asarray(weights, dtype=float)
    variance = w @ c @ w
    if not np.isfinite(variance) or variance <= 0:
        raise ValueError("Risk decomposition requires positive variance")
    marginal = c @ w / np.sqrt(variance)
    return marginal, w * marginal


def risk_parity(cov):
    """At the positive optimum x_i (Cx)_i = 1. Normalize to unit capital."""
    c = _matrix(cov)
    if np.linalg.eigvalsh(c)[0] <= 0:
        raise ValueError("Use positive definite covariance for parity")
    c = c / c.diagonal().mean()
    # Solve the first-order conditions directly in positive coordinates.
    result = least_squares(lambda x: x*(c @ x)-1, 1 / np.sqrt(c.diagonal()),
                           jac=lambda x: np.diag(c @ x) + x[:, None]*c,
                           bounds=(1e-12, np.inf), gtol=1e-12)
    x = result.x
    if not result.success or np.max(abs(x*(c @ x)-1)) > 1e-5:
        raise ArithmeticError("Risk budgets did not converge")
    return x / x.sum()


def exposure(volatility, target=.10):
    """Fraction invested in the risky sleeve. No borrowing."""
    if not np.isfinite([volatility, target]).all() or min(volatility, target) < 0:
        raise ValueError("Expected finite nonnegative volatilities")
    if target == 0:
        return 0.
    return 1. if volatility <= target else target / volatility
