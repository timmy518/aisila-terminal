"""조위 관측값 연속 초과 시간."""


def trailing_minutes(residuals, limit):
    run = 0
    for value in reversed(residuals):
        if abs(value) > limit:
            run += 1
        else:
            break
    return run
