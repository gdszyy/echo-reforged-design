"""Independent, read-only E5 audit surface for DH-PILOT-02.

This package intentionally depends only on the Python standard library.  In
particular, it never imports the simulator, batch runner, or negative-gate
implementation whose output it audits.
"""

from .artifacts import ARTIFACT_NAMES, build_e5_artifacts, write_artifacts_once
from .independent import (
    AuditFailure,
    AuditResult,
    audit_archive,
    audit_formation_archive,
    canonical_json,
    derive_f_master,
    derive_r_master,
    f_random_conditions,
    load_strict_json,
    r_random_conditions,
    sha256_file,
    sha256_json,
)

__all__ = [
    "ARTIFACT_NAMES",
    "AuditFailure",
    "AuditResult",
    "audit_archive",
    "audit_formation_archive",
    "build_e5_artifacts",
    "canonical_json",
    "derive_f_master",
    "derive_r_master",
    "f_random_conditions",
    "load_strict_json",
    "r_random_conditions",
    "sha256_file",
    "sha256_json",
    "write_artifacts_once",
]
