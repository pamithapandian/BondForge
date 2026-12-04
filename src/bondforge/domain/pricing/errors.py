"""Pricing errors with distinct input, cash-flow, and solver failure types."""


class PricingError(ValueError):
    """Base class for invalid pricing requests."""


class NoFutureCashFlowsError(PricingError):
    pass


class YieldBracketError(PricingError):
    pass


class YieldConvergenceError(PricingError):
    pass
