import fnmatch


def is_ignored(gitignore_text, path, is_dir=False):
    parts = path.split("/")
    ignored = False
    for raw in gitignore_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        if negate:
            line = line[1:]
        dir_only = line.endswith("/")
        line = line.rstrip("/")
        anchored = line.startswith("/")
        line = line.lstrip("/")
        if line.startswith("**/"):
            line = line[3:]
            anchored = False
        matched = False
        # check the path itself and every parent directory
        for i in range(1, len(parts) + 1):
            candidate = "/".join(parts[:i])
            candidate_is_dir = is_dir or i < len(parts)
            if dir_only and not candidate_is_dir:
                continue
            if anchored or "/" in line:
                if fnmatch.fnmatchcase(candidate, line):
                    matched = True
            elif fnmatch.fnmatchcase(parts[i - 1], line):
                matched = True
        if matched:
            ignored = not negate
    return ignored
