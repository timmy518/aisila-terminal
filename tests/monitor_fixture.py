def _monitor_code(case, name):
    """공개판의 강진 모니터 모듈에 실행 가능한 문장이 남으면 실패한다."""
    import ast
    from pathlib import Path
    import main
    if len(main.app.routes) == 81:
        path = Path(main.__file__).parent / "seismic" / "monitor" / (name + ".py")
        case.assertFalse(ast.parse(path.read_text(encoding="utf-8")).body, name)
        return False
    case.assertEqual(len(main.app.routes), 86)
    return True
