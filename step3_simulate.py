
import csv
import os
import shutil
import subprocess
import argparse
from pathlib import Path

# ------------------------------------------------
# 1. FILE LOCATIONS
# ------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

TEMPLATE_FILE = BASE_DIR / "bandpass_template.net"
CSV_FILE = BASE_DIR / "sampled_values.csv"

OUTPUT_DIR = BASE_DIR / "simulation_runs"

# Leave None for automatic detection.
# Add your exact LTspice.exe path here if detection fails.
LTSPICE_EXE = None

# ------------------------------------------------
# 2. FIND LTSPICE
# ------------------------------------------------

def find_ltspice():

    if LTSPICE_EXE:
        path = Path(LTSPICE_EXE)
        if path.is_file():
            return path
        raise FileNotFoundError(f"LTspice not found: {path}")

    candidates = []

    local_app_data = os.environ.get("LOCALAPPDATA")

    if local_app_data:
        candidates.append(
            Path(local_app_data)
            / "Programs" / "ADI" / "LTspice"
            / "LTspice.exe"
        )

    candidates.append(
        Path(r"C:\Program Files\ADI\LTspice\LTspice.exe")
    )

    for path in candidates:
        if path.is_file():
            return path

    found = shutil.which("LTspice.exe")

    if found:
        return Path(found)

    raise FileNotFoundError(
        "LTspice.exe not found. Set LTSPICE_EXE "
        "to its full path in this script."
    )


# ------------------------------------------------
# 3. READ TEMPLATE
# ------------------------------------------------

try:
    template = TEMPLATE_FILE.read_text(encoding="utf-8-sig")
    output_encoding = "utf-8"
except UnicodeDecodeError:
    template = TEMPLATE_FILE.read_text(encoding="cp1252")
    output_encoding = "cp1252"


# ------------------------------------------------
# 4. REPLACE COMPONENT VALUES
# ------------------------------------------------

def create_netlist(row, run_number):

    netlist = template

    placeholders = {
        "__R1_VAL__": row["R1"],
        "__R2_VAL__": row["R2"],
        "__R3_VAL__": row["R3"],
        "__C1_VAL__": row["C1"],
        "__C2_VAL__": row["C2"]
    }

    for placeholder, value in placeholders.items():

        if netlist.count(placeholder) != 1:
            raise ValueError(
                f"{placeholder} must appear exactly once "
                "in bandpass_template.net"
            )

        # Convert to a SPICE-compatible numeric value.
        formatted_value = f"{float(value):.12g}"

        netlist = netlist.replace(
            placeholder,
            formatted_value
        )

    if "__" in netlist:
        raise ValueError(
            "An unreplaced placeholder remains in the netlist."
        )

    netlist_path = OUTPUT_DIR / f"run_{run_number:04d}.net"

    netlist_path.write_text(
        netlist,
        encoding=output_encoding
    )

    return netlist_path


# ------------------------------------------------
# 5. RUN LTSPICE IN BATCH MODE
# ------------------------------------------------

def simulate(netlist_path, run_number, ltspice_path):

    raw_path = netlist_path.with_suffix(".raw")
    log_path = netlist_path.with_suffix(".log")

    # Remove old output files before rerunning.
    raw_path.unlink(missing_ok=True)
    log_path.unlink(missing_ok=True)

    command = [
        str(ltspice_path),
        "-b",
        str(netlist_path)
    ]

    try:

        result = subprocess.run(
            command,
            cwd=str(OUTPUT_DIR),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=120
        )

    except subprocess.TimeoutExpired:
        print(f"Run {run_number}: TIMEOUT")
        return False, raw_path, log_path

    success = (
        result.returncode == 0
        and raw_path.exists()
        and raw_path.stat().st_size > 0
    )

    if success:
        print(f"Run {run_number}: SUCCESS")

    else:

        print(f"Run {run_number}: FAILED")

        if log_path.exists():
            print("\nLast lines of LTspice log:")

            log_text = log_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            print("\n".join(log_text.splitlines()[-25:]))

        if result.stderr:
            print("\nLTspice error output:")
            print(result.stderr[-2000:])

    return success, raw_path, log_path


# ------------------------------------------------
# 6. MAIN PROGRAM
# ------------------------------------------------

def main():

    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--test-one",
        action="store_true",
        help="Run only the first simulation."
    )

    group.add_argument(
        "--all",
        action="store_true",
        help="Run all 1000 simulations."
    )

    args = parser.parse_args()

    # Default: run only one test.
    run_all = args.all

    ltspice_path = find_ltspice()

    print("LTspice found:", ltspice_path)

    if not TEMPLATE_FILE.exists():
        raise FileNotFoundError(TEMPLATE_FILE)

    if not CSV_FILE.exists():
        raise FileNotFoundError(CSV_FILE)

    OUTPUT_DIR.mkdir(exist_ok=True)

    # Read all sampled component combinations.
    with CSV_FILE.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)
        rows = list(reader)

    if len(rows) != 1000:
        raise ValueError(
            f"Expected 1000 samples, found {len(rows)}."
        )

    required_columns = {"R1", "R2", "R3", "C1", "C2"}

    if not required_columns.issubset(reader.fieldnames or []):
        raise ValueError("CSV is missing component columns.")

    total = len(rows) if run_all else 1

    # Save status after every completed simulation.
    status_file = OUTPUT_DIR / "simulation_status.csv"

    with status_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Run",
            "Status",
            "Netlist",
            "RAW",
            "LOG"
        ])

        for index, row in enumerate(rows[:total], start=1):

            print(f"\nStarting simulation {index}/{total}")

            netlist_path = create_netlist(row, index)

            success, raw_path, log_path = simulate(
                netlist_path,
                index,
                ltspice_path
            )

            writer.writerow([
                index,
                "SUCCESS" if success else "FAILED",
                netlist_path.name,
                raw_path.name,
                log_path.name
            ])

            file.flush()

            if not success:
                print("\nExecution stopped due to simulation failure.")
                print("Fix the error before proceeding.")
                return

    if run_all:
        print("\nALL 1000 SIMULATIONS COMPLETED!")

    else:
        print("\nTEST SIMULATION COMPLETED!")
        print("Check the generated RAW and LOG files.")
        print("After verification, run the complete batch.")


if __name__ == "__main__":
    main()
