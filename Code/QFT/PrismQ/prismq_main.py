import argparse
import os
import sys
import time

from rich.console import Console
from rich.status import Status

from Code.utils import ResourceMonitor
from Code.utils.results_handler import ResultsHandler

from .runner import Runner


def main():
    """Run the QFT algorithm benchmark with PRISM-Q."""
    parser = argparse.ArgumentParser(
        description=(
            "Run the Quantum Fourier Transform (QFT) with a specified number "
            "of qubits and iterations"
        ),
    )
    parser.add_argument(
        "n",
        type=str,
        help="Number of qubits or range (e.g., '4' or '4-7')",
    )
    parser.add_argument(
        "num_iterations",
        type=str,
        help="Number of iterations or range (e.g., '512' or '512-1024')",
    )
    parser.add_argument(
        "--cores",
        type=int,
        default=os.cpu_count() or 1,
        help="Number of CPU cores to use",
    )
    parser.add_argument(
        "--no-ram",
        action="store_false",
        dest="ram",
        default=True,
        help="Do not monitor RAM",
    )
    parser.add_argument(
        "--no-cpu",
        action="store_false",
        dest="cpu",
        default=True,
        help="Do not monitor CPU",
    )
    args = parser.parse_args()

    if "-" in args.n:
        start, end = map(int, args.n.split("-"))
        if start >= end:
            print("Error: Invalid range of qubits.")
            sys.exit(1)
        qubits_list = range(start, end + 1)
    else:
        n = int(args.n)
        if n <= 2:
            print("Error: Number of qubits must be greater than 2.")
            sys.exit(1)
        qubits_list = [n]

    if "-" in args.num_iterations:
        start, end = map(int, args.num_iterations.split("-"))
        if start >= end or start <= 0 or (start & (start - 1)) != 0:
            print(
                "Error: Invalid range of iterations. Start must be a power "
                "of 2 and less than end."
            )
            sys.exit(1)
        iterations_list = []
        current = start
        while current <= end:
            iterations_list.append(current)
            current *= 2
    else:
        num_iterations = int(args.num_iterations)
        if num_iterations <= 0 or (num_iterations & (num_iterations - 1)) != 0:
            print("Error: Number of iterations must be a positive power of 2.")
            sys.exit(1)
        iterations_list = [num_iterations]

    actual_cores = os.cpu_count() or 1
    args.cores = max(1, min(args.cores, actual_cores))

    results_dir = (
        f"results_{args.n}_qubits_{args.num_iterations}_iterations"
        f"_{args.cores}_cores"
    )
    index = 0
    base_dir = results_dir
    while os.path.exists(results_dir):
        index += 1
        results_dir = f"{base_dir}({index})"
    os.makedirs(results_dir)

    console = Console(record=True)
    times_file_name = f"QFT_data_prismq_{args.n}"
    results_handler = ResultsHandler(times_file_name, results_dir, console)

    for n in qubits_list:
        for num_iterations in iterations_list:
            results_handler.display_header(
                "QFT", "PRISM-Q", n, num_iterations, args.cores
            )
            cpu_monitor = (
                ResourceMonitor.CPUMonitor(interval=0.1) if args.cpu else None
            )
            ram_monitor = (
                ResourceMonitor.RAMMonitor(interval=0.1) if args.ram else None
            )
            ram_csv_file = os.path.join(results_dir, f"ram_usage_n{n}.csv")
            runner = Runner(
                n,
                num_iterations,
                args.cores,
                ram_monitor,
                cpu_monitor,
                console,
                ram_csv_file,
            )

            with Status(
                "[bold bright_cyan]⚛  Initializing quantum circuit...[/]",
                console=console,
                spinner="dots",
            ):
                time.sleep(0.5)

            results = runner.run()

            results_handler.display_timing_table(results)
            results_handler.display_usage_table(results)
            results_handler.display_run_summary(results)
            results_handler.save_to_csv(results)

    csv_path = os.path.join(results_dir, f"{times_file_name}.csv")
    if args.ram:
        ResourceMonitor.plot_ram_avg_from_results(csv_path)
    if args.cpu:
        ResourceMonitor.plot_cpu_avg_from_results(csv_path)

    ResourceMonitor.plot_combined_dashboard(csv_path)
    ResourceMonitor.plot_time_from_csv(csv_path)
    results_handler.save_console_output()


if __name__ == "__main__":
    main()
