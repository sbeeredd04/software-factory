def tag(code, small=False):
    """Label a box using its code of one to seven ASCII letters or digits.

    Small tags omit the Box- prefix.
    """
    return code if small else "Box-" + code
