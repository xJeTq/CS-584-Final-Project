"""Build the course package and a self-contained Overleaf source archive."""
import argparse
import hashlib
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
RELEASE = REPORT / "releases/2026-11-30-final"
INPUT = re.compile(r"\\input\{([^}]+)\}")
IMAGE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")


def flatten(path):
    """Inline section/table files so the shared project needs just one new TeX file."""
    return INPUT.sub(lambda match: flatten(REPORT / (match[1] + ".tex")), path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    dest = parser.parse_args().output
    dest.mkdir(parents=True, exist_ok=True)
    source = flatten(REPORT / "main.tex")
    images = sorted(set(IMAGE.findall(source)))
    with zipfile.ZipFile(dest / "portable-source.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("main.tex", source)
        for name in ["neurips_2024.sty", *images]:
            archive.write(REPORT / name, name)
    (dest / "cs584_final.tex").write_text(source)
    with zipfile.ZipFile(RELEASE / "source.zip") as frozen:
        if frozen.read("cs584_final.tex").decode() != source:
            raise ValueError("Report source differs from the final Overleaf export. Update the versioned release before packaging.")
    course = dest / "CS584-final.zip"
    files = [ROOT / name for name in ("README.md", "CONTRIBUTIONS.md", "requirements.txt",
                                      "requirements.lock.txt", "requirements-C.txt")]
    for dirname in ("src", "scripts", "data", "results", "docs", "history", "tests", "notebooks", "report"):
        for path in sorted((ROOT / dirname).rglob("*")):
            relative = path.relative_to(ROOT)
            if (not path.is_file() or path.name.startswith(".") or "__pycache__" in path.parts
                    or path.suffix in {".aux", ".log", ".out", ".pyc"}
                    or relative.parts[:2] in {("report", "releases"), ("data", "raw")}):
                continue
            files.append(path)
    with zipfile.ZipFile(course, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, str(path.relative_to(ROOT)))
        for name in ("source.zip", "report.pdf", "README.md", "CHECKS.md"):
            archive.write(RELEASE / name, str((RELEASE / name).relative_to(ROOT)))
    with zipfile.ZipFile(course) as archive:
        if archive.testzip() is not None:
            raise ValueError("Corrupt course archive")
    for path in (course, RELEASE / "source.zip", RELEASE / "report.pdf"):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path)

if __name__ == "__main__":
    main()
