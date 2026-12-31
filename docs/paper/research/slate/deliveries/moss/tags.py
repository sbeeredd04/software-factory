def tag(code, *, small=False):
    """Label a box using its code of one to seven ASCII letters or digits."""
    return code if small else "Box-" + code
