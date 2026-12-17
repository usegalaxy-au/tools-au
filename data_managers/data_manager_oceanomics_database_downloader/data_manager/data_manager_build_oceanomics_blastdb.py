#!/usr/bin/env python3
"""Download preformatted OceanOmics BLAST+ v5 databases with aws s3 sync
and register them in a Galaxy tool data table (default: 'blastdb')."""

import json
import optparse
import os
import re
import shutil
import subprocess
import sys

S3_PREFIX = "s3://minderoo-oceanomics/Databases/eDNA"
VERSION_RE = re.compile(r"^[A-Za-z0-9._-]+$")
VOLUME_SUFFIX_RE = re.compile(r"\.\d{2,}$")


def detect_blast_db_prefix(directory, fallback_name):
    """Find the BLAST+ database base name (e.g. 'v1.0.1.fasta').

    Prefers a .nal alias file (multi-volume DBs), then .ndb/.nin, stripping
    any volume number such as '.00'. Falls back to '<fallback_name>.fasta'.
    """
    files = sorted(os.listdir(directory))
    for ext in (".nal", ".ndb", ".nin"):
        for fname in files:
            if fname.endswith(ext):
                base = fname[: -len(ext)]
                if ext != ".nal":
                    base = VOLUME_SUFFIX_RE.sub("", base)
                return base
    return f"{fallback_name}.fasta"


def main():
    parser = optparse.OptionParser()
    parser.add_option(
        "-f",
        "--filename",
        dest="filename",
        action="store",
        type="string",
        default=None,
        help="Galaxy Data Manager input/output JSON filename",
    )
    parser.add_option(
        "-t",
        "--tool_data_table_name",
        dest="tool_data_table_name",
        action="store",
        type="string",
        default="blastdb",
        help="Target Galaxy tool data table name",
    )
    options, _ = parser.parse_args()

    if not options.filename:
        sys.exit("Error: --filename is required")

    with open(options.filename, "r", encoding="utf-8") as fh:
        params = json.load(fh)

    target_directory = params["output_data"][0]["extra_files_path"]
    os.makedirs(target_directory, exist_ok=True)

    param_dict = params["param_dict"]
    blastdb_name = (
        param_dict.get("database") or param_dict.get("blastdb_name") or ""
    ).strip().strip("/")
    if not blastdb_name or not VERSION_RE.match(blastdb_name):
        sys.exit(f"Error: invalid or missing database version: {blastdb_name!r}")

    if shutil.which("aws") is None:
        sys.exit("Error: 'aws' command not found; awscli must be installed")

    s3_uri = f"{S3_PREFIX}/{blastdb_name}/"
    args = ["aws", "s3", "sync", "--no-sign-request", s3_uri, f"{target_directory}/"]
    proc = subprocess.run(args, shell=False)
    if proc.returncode != 0:
        sys.exit(f"Error obtaining blastdb from {s3_uri} (exit code {proc.returncode})")

    if not os.listdir(target_directory):
        sys.exit(f"Error: No files downloaded into {target_directory}")

    db_prefix = detect_blast_db_prefix(target_directory, blastdb_name)

    # 'value' and 'name' are the data table columns; 'path' is kept for
    # compatibility, and 'db_prefix' is passed through to
    # data_manager_conf.xml templating (NOT a data table column).
    data_table_entry = {
        "value": f"oceanomics_edna_{blastdb_name}",
        "name": f"OceanOmics curated eDNA {blastdb_name}",
        "path": blastdb_name,
        "db_prefix": db_prefix,
    }
    data_manager_dict = {
        "data_tables": {options.tool_data_table_name: [data_table_entry]}
    }

    with open(options.filename, "w", encoding="utf-8") as fh:
        json.dump(data_manager_dict, fh, sort_keys=True)


if __name__ == "__main__":
    main()
