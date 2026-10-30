import csv
import random

# Fixed random seed for reproducibility
rng = random.Random(42)

# Number of simulations
N = 1000

# Nominal component values (SI units)
nominal = {
    "R1": 39.8e3,
    "R2": 1.66e3,
    "R3": 159.2e3,
    "C1": 10e-9,
    "C2": 10e-9
}

# Generate random component values
with open("sampled_values.csv", "w", newline="") as file:

    columns = ["Run"] + list(nominal.keys())
    writer = csv.DictWriter(file, fieldnames=columns)

    writer.writeheader()

    for i in range(N):

        row = {"Run": i + 1}

        for component, value in nominal.items():

            error = rng.uniform(-0.05, 0.05)

            actual_value = value * (1 + error)

            row[component] = actual_value

        writer.writerow(row)

print("Sampling completed!")
print(f"Generated {N} component combinations.")
print("Saved to sampled_values.csv")
