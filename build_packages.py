"""Build reproducible Research Audit Skill ZIPs and detached checksums."""
from datetime import date
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
SKILLS = {
    "cycle-rate-audit": "audit_cycle_rate.py",
    "cnt-percolation-audit": "audit_percolation.py",
}
RELEASE_DATE = date(2026, 11, 29)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    checksums = []
    for name, script in SKILLS.items():
        package = output / f"{name}.zip"
        members = ("SKILL.md", "references/sample.json", f"scripts/{script}")
        with ZipFile(package, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for member in members:
                metadata = ZipInfo(
                    f"{name}/{member}",
                    date_time=(RELEASE_DATE.year, RELEASE_DATE.month, RELEASE_DATE.day, 0, 0, 0),
                )
                metadata.compress_type = ZIP_DEFLATED
                metadata.external_attr = 0o100644 << 16
                source = ROOT / "skills" / name / member
                archive.writestr(metadata, source.read_bytes())
        checksums.append(f"{sha256(package.read_bytes()).hexdigest()}  {package.name}")
    (output / "SHA256SUMS.txt").write_bytes(("\n".join(checksums) + "\n").encode("ascii"))


if __name__ == "__main__":
    build(ROOT / "dist")
