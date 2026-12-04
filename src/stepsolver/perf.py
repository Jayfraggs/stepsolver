"""Performance utilities: call counters, soft time budgets, lazy helpers, and memoization.

Thread-safety guarantee:
All shared caches (`solve_cache`, `simplify_cache`, `ode_cache`) are bounded LRU caches
protected by re-entrant locks (`threading.RLock`). Only immutable finished values
(`SolveResult`, frozen SymPy expressions, frozen classification records) are stored.
Timed-out, cancelled, or caller-backend-injected calls are never cached.
"""

from __future__ import annotations

import signal
import threading
import time
from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, cast

if TYPE_CHECKING:
    from collections.abc import Generator

    import sympy as sp

    from stepsolver.ast import SolutionDomain

DEFAULT_STAGE_TIME_BUDGET_MS = 10_000
_MAX_CACHE_ENTRIES = 2_048
_SOFT_TIMEOUT_MSG = "Symbolic computation exceeded soft time budget."


class SoftTimeoutError(RuntimeError):
    """Raised internally when a symbolic stage exceeds its soft wall-clock budget."""


class ThreadSafeLRUCache[KT, VT]:
    """Bounded thread-safe LRU cache storing immutable values."""

    def __init__(self, maxsize: int = _MAX_CACHE_ENTRIES) -> None:
        """Initialize a bounded LRU cache with at most ``maxsize`` entries."""
        self._maxsize = maxsize
        self._data: OrderedDict[KT, VT] = OrderedDict()
        self._lock = threading.RLock()

    def get(self, key: KT) -> VT | None:
        """Return the cached value for ``key`` or ``None``, refreshing recency."""
        with self._lock:
            value = self._data.get(key)
            if value is not None:
                self._data.move_to_end(key)
            return value

    def put(self, key: KT, value: VT) -> None:
        """Insert or update ``key`` and evict oldest entries past ``maxsize``."""
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
            self._data[key] = value
            while len(self._data) > self._maxsize:
                self._data.popitem(last=False)

    def clear(self) -> None:
        """Remove all entries from this cache."""
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        """Return the number of entries currently cached."""
        with self._lock:
            return len(self._data)


_SOLVE_CACHE: ThreadSafeLRUCache[tuple[object, ...], object] = ThreadSafeLRUCache(2_048)
_SIMPLIFY_CACHE: ThreadSafeLRUCache[tuple[str, str | None], object] = ThreadSafeLRUCache(2_048)
_ODE_CLASSIFY_CACHE: ThreadSafeLRUCache[tuple[str, str], object] = ThreadSafeLRUCache(512)
_ODE_VERIFY_CACHE: ThreadSafeLRUCache[tuple[str, str, str], tuple[bool, object]] = (
    ThreadSafeLRUCache(512)
)


def solve_cache_get(key: tuple[object, ...]) -> object | None:
    """Look up a memoized immutable SolveResult."""
    return _SOLVE_CACHE.get(key)


def solve_cache_put(key: tuple[object, ...], value: object) -> None:
    """Store an immutable completed SolveResult in the LRU cache."""
    _SOLVE_CACHE.put(key, value)


def ode_cache_get(key: tuple[str, str]) -> object | None:
    """Look up a cached ODE classification / solution record."""
    return _ODE_CLASSIFY_CACHE.get(key)


def ode_cache_put(key: tuple[str, str], value: object) -> None:
    """Cache an ODE classification / solution record."""
    _ODE_CLASSIFY_CACHE.put(key, value)


def ode_verify_cache_get(key: tuple[str, str, str]) -> tuple[bool, object] | None:
    """Look up a cached ``checkodesol`` result."""
    return _ODE_VERIFY_CACHE.get(key)


def ode_verify_cache_put(key: tuple[str, str, str], value: tuple[bool, object]) -> None:
    """Store a verified ``checkodesol`` result."""
    _ODE_VERIFY_CACHE.put(key, value)


def clear_perf_caches() -> None:
    """Clear all StepSolver performance, simplify, ODE, and solve caches."""
    _SOLVE_CACHE.clear()
    _SIMPLIFY_CACHE.clear()
    _ODE_CLASSIFY_CACHE.clear()
    _ODE_VERIFY_CACHE.clear()


# ---------------------------------------------------------------------------
# Deterministic SymPy hotspot call counter (zero overhead when inactive)
# ---------------------------------------------------------------------------

_COUNTER_LOCK = threading.RLock()
_COUNTER_NAMES: tuple[str, ...] = ("simplify", "solve", "dsolve", "classify_ode", "integrate")


@dataclass(slots=True)
class SympyCallStats:
    """Counts calls to expensive SymPy entrypoints inside ``count_sympy_calls``."""

    counts: dict[str, int] = field(default_factory=lambda: dict.fromkeys(_COUNTER_NAMES, 0))


class _ObjectCallable(Protocol):
    def __call__(self, *args: object, **kwargs: object) -> object: ...


@contextmanager
def count_sympy_calls() -> Generator[SympyCallStats, None, None]:
    """Deterministically count calls to ``sp.simplify/solve/dsolve/classify_ode/integrate``.

    Yields:
        SympyCallStats: Mutable counter mapping updated during the context.
    """
    import sympy as sp  # ruff: ignore[import-outside-top-level]

    stats = SympyCallStats()
    originals: dict[str, _ObjectCallable] = {}
    with _COUNTER_LOCK:
        for name in _COUNTER_NAMES:
            orig = cast("_ObjectCallable", getattr(sp, name))
            originals[name] = orig

            def _make_wrapper(
                fn_name: str,
                target: _ObjectCallable,
            ) -> _ObjectCallable:
                def _wrapped(*args: object, **kwargs: object) -> object:
                    stats.counts[fn_name] += 1
                    return target(*args, **kwargs)

                return _wrapped

            setattr(sp, name, _make_wrapper(name, orig))
        try:
            yield stats
        finally:
            for name, orig in originals.items():
                setattr(sp, name, orig)


# ---------------------------------------------------------------------------
# Soft wall-clock deadline (cooperative + main-thread POSIX ITIMER_REAL guard)
# ---------------------------------------------------------------------------

_DEADLINE_LOCAL = threading.local()


def _current_deadline() -> float | None:
    stack: list[float] | None = getattr(_DEADLINE_LOCAL, "deadlines", None)
    return stack[-1] if stack else None


def check_time_budget() -> None:
    """Raise ``SoftTimeoutError`` if the active soft time budget has elapsed."""
    deadline = _current_deadline()
    if deadline is not None and time.perf_counter() > deadline:
        raise SoftTimeoutError(_SOFT_TIMEOUT_MSG)


def _on_alarm(_signum: int, _frame: object) -> None:
    raise SoftTimeoutError(_SOFT_TIMEOUT_MSG)


def _try_arm_itimer(timeout_s: float) -> tuple[bool, bool]:
    """Attempt to install a main-thread POSIX ITIMER_REAL guard safely."""
    current_timer = signal.getitimer(signal.ITIMER_REAL)[0]
    current_handler = signal.getsignal(signal.SIGALRM)
    if current_timer <= 0.0 and current_handler in {signal.SIG_DFL, signal.SIG_IGN}:
        restore_sig_ign = current_handler == signal.SIG_IGN
        signal.signal(signal.SIGALRM, _on_alarm)
        signal.setitimer(signal.ITIMER_REAL, timeout_s)
        return True, restore_sig_ign
    return False, False


@contextmanager
def soft_time_budget(budget_ms: float | None) -> Generator[None, None, None]:
    """Enforce a soft wall-clock budget for symbolic execution stages.

    Yields:
        None: Control returns to the caller while the budget guard is active.
    """
    if budget_ms is None or budget_ms <= 0:
        yield
        return
    timeout_s = max(0.001, float(budget_ms) / 1000.0)
    deadline = time.perf_counter() + timeout_s
    stack: list[float] | None = getattr(_DEADLINE_LOCAL, "deadlines", None)
    if stack is None:
        stack = []
        _DEADLINE_LOCAL.deadlines = stack
    stack.append(deadline)

    installed_signal = False
    restore_sig_ign = False
    can_signal = (
        hasattr(signal, "SIGALRM")
        and hasattr(signal, "setitimer")
        and threading.current_thread() is threading.main_thread()
    )
    if can_signal:
        try:
            installed_signal, restore_sig_ign = _try_arm_itimer(timeout_s)
        except (OSError, RuntimeError, ValueError):
            installed_signal = False
    try:
        yield
    finally:
        stack.pop()
        if installed_signal:
            try:
                signal.setitimer(signal.ITIMER_REAL, 0.0)
                signal.signal(signal.SIGALRM, signal.SIG_IGN if restore_sig_ign else signal.SIG_DFL)
            except (OSError, RuntimeError, ValueError):
                pass


# ---------------------------------------------------------------------------
# Staged simplification with canonical key memoization
# ---------------------------------------------------------------------------


def staged_simplify(
    expression: sp.Basic,
    *,
    domain: SolutionDomain | None = None,
) -> sp.Basic:
    """Normalize ``expression`` via cheap class-specific stages before ``sp.simplify``."""
    import sympy as sp  # ruff: ignore[import-outside-top-level]

    if isinstance(expression, (sp.Integer, sp.Rational, sp.Symbol, sp.Float)):
        return expression
    if expression in {sp.pi, sp.E, sp.I, sp.oo, -sp.oo, sp.zoo, sp.nan, sp.true, sp.false}:
        return expression

    dom_key = domain.value if domain is not None else None
    cache_key = (sp.srepr(expression), dom_key)
    cached = _SIMPLIFY_CACHE.get(cache_key)
    if cached is not None:
        return cast("sp.Basic", cached)

    check_time_budget()
    result: sp.Basic = expression
    if isinstance(expression, sp.Expr):
        if expression.free_symbols and expression.is_polynomial():
            result = sp.expand(expression)
        elif expression.free_symbols and expression.is_rational_function():
            result = sp.cancel(expression)
        elif expression.has(
            sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc, sp.sinh, sp.cosh, sp.tanh
        ):
            result = sp.trigsimp(expression)
            if result == expression and not expression.free_symbols:
                result = sp.simplify(expression)
        else:
            result = sp.simplify(expression)
    else:
        result = sp.simplify(expression)

    _SIMPLIFY_CACHE.put(cache_key, result)
    return result
