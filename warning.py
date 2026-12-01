from warnings import deprecated

@deprecated("Use new_calculate() instead")
def old_calculate(x: int, y: int) -> int:
    return x + y

old_calculate(2, 3)