import csv
import argparse
from pathlib import Path

import numpy as np
from spicelib import RawRead


# ---------------------------------------------
# 1. FILE LOCATIONS
# ---------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

SAMPLE_FILE = BASE_DIR / "sampled_values.csv"
SIMULATION_DIR = BASE_DIR / "simulation_runs"

OUTPUT_FILE = BASE_DIR / "runs.csv"


# ---------------------------------------------
# 2. INTERPOLATION FUNCTION
# ---------------------------------------------

def interpolate_crossing(f1, y1, f2, y2, target):

    if y2 == y1:
        raise ValueError("Cannot interpolate: equal gain values.")

    return f1 + (target - y1) * (f2 - f1) / (y2 - y1)


# ---------------------------------------------
# 3. MEASURE ONE SIMULATION
# ---------------------------------------------

def measure_simulation(raw_file):

    # Read LTspice RAW file
    #raw = RawRead(str(raw_file), verbose=False)
    raw = RawRead(str(raw_file), traces_to_read="*", verbose=False)

    # Identify output voltage trace
    trace_names = raw.get_trace_names()

    trace_lookup = {
        name.lower(): name for name in trace_names
    }

    if "v(out)" not in trace_lookup:
        raise ValueError(
            f"V(out) not found. Available traces: {trace_names}"
        )

    # Extract frequency and output voltage
    #frequency = np.asarray(raw.get_axis(), dtype=float)
    frequency_raw = np.asarray(raw.get_axis())
    frequency = np.real(frequency_raw).astype(float)

    output_voltage = np.asarray(
        raw.get_trace(trace_lookup["v(out)"]).get_wave()
    )

    # Check data
    if len(frequency) != len(output_voltage):
        raise ValueError("Frequency and voltage lengths differ.")

    if len(frequency) < 10:
        raise ValueError("Insufficient AC sweep points.")

    # AC input voltage is 1 V in our netlist.
    # Therefore |V(out)| gives the voltage gain.
    gain = np.abs(output_voltage)

    if not np.all(np.isfinite(gain)):
        raise ValueError("Non-finite gain values found.")

    if np.any(gain <= 0):
        raise ValueError("Zero or negative gain magnitude found.")

    # Convert gain into dB
    gain_db = 20 * np.log10(gain)

    # -----------------------------------------
    # PEAK GAIN AND CENTRE FREQUENCY
    # -----------------------------------------

    peak_index = int(np.argmax(gain))

    peak_gain = float(gain[peak_index])

    peak_gain_db = float(gain_db[peak_index])

    f0 = float(frequency[peak_index])

    # -----------------------------------------
    # -3 dB TARGET
    # -----------------------------------------

    target_db = peak_gain_db - 3.01029995664

    # -----------------------------------------
    # LOWER -3 dB CROSSING
    # -----------------------------------------

    left_candidates = np.where(
        (gain_db[:peak_index] <= target_db) &
        (gain_db[1:peak_index + 1] >= target_db)
    )[0]

    if len(left_candidates) == 0:
        raise ValueError("Lower -3 dB crossing not found.")

    left_index = int(left_candidates[-1])

    fL = interpolate_crossing(
        frequency[left_index],
        gain_db[left_index],
        frequency[left_index + 1],
        gain_db[left_index + 1],
        target_db
    )

    # -----------------------------------------
    # UPPER -3 dB CROSSING
    # -----------------------------------------

    right_candidates = np.where(
        (gain_db[peak_index:-1] >= target_db) &
        (gain_db[peak_index + 1:] <= target_db)
    )[0]

    if len(right_candidates) == 0:
        raise ValueError("Upper -3 dB crossing not found.")

    right_index = peak_index + int(right_candidates[0])

    fH = interpolate_crossing(
        frequency[right_index],
        gain_db[right_index],
        frequency[right_index + 1],
        gain_db[right_index + 1],
        target_db
    )

    # -----------------------------------------
    # BANDWIDTH
    # -----------------------------------------

    bandwidth = float(fH - fL)

    return {
        "f0_Hz": f0,
        "fL_Hz": float(fL),
        "fH_Hz": float(fH),
        "bandwidth_Hz": bandwidth,
        "peak_gain_V_per_V": peak_gain,
        "peak_gain_dB": peak_gain_db
    }


# ---------------------------------------------
# 4. MAIN PROGRAM
# ---------------------------------------------

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all 1000 simulations."
    )

    args = parser.parse_args()

    # Read sampled component values
    with open(SAMPLE_FILE, "r", newline="") as file:
        samples = list(csv.DictReader(file))

    if len(samples) != 1000:
        raise ValueError(
            f"Expected 1000 samples, found {len(samples)}"
        )

    total = len(samples) if args.all else 1

    output_columns = [
        "Run",
        "R1", "R2", "R3", "C1", "C2",
        "f0_Hz",
        "fL_Hz",
        "fH_Hz",
        "bandwidth_Hz",
        "peak_gain_V_per_V",
        "peak_gain_dB",
        "Status",
        "Error"
    ]

    with open(
        OUTPUT_FILE,
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=output_columns
        )

        writer.writeheader()

        for index, sample in enumerate(samples[:total], start=1):

            raw_file = (
                SIMULATION_DIR / f"run_{index:04d}.raw"
            )

            print(f"\nMeasuring run {index}/{total}")

            result = {
                "Run": index,
                "R1": sample["R1"],
                "R2": sample["R2"],
                "R3": sample["R3"],
                "C1": sample["C1"],
                "C2": sample["C2"]
            }

            try:

                if not raw_file.exists():
                    raise FileNotFoundError(raw_file)

                measurements = measure_simulation(raw_file)

                result.update(measurements)

                result["Status"] = "SUCCESS"
                result["Error"] = ""

                print(
                    f"f0 = {measurements['f0_Hz']:.3f} Hz"
                )

                print(
                    f"BW = {measurements['bandwidth_Hz']:.3f} Hz"
                )

                print(
                    f"Peak gain = {measurements['peak_gain_dB']:.3f} dB"
                )

            except Exception as error:

                result["Status"] = "FAILED"
                result["Error"] = str(error)

                print("Measurement failed:", error)

            writer.writerow(result)
            file.flush()

    if args.all:
        print("\nALL MEASUREMENTS PROCESSED.")

    else:
        print("\nFIRST MEASUREMENT COMPLETED.")

    print("Output saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
