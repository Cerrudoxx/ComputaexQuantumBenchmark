import math
import time

import numpy as np
import prism_q
from prism_q import BackendKind, CircuitBuilder
from rich.console import Console

Z_MATRIX = np.array([[1, 0], [0, -1]], dtype=complex)


class Runner:
    """Run Grover's algorithm and measure its performance using PRISM-Q.

    The statevector backend is pinned so that PRISM-Q is measured as a
    statevector simulator, like the other frameworks in this suite, rather
    than letting it pick a backend from the circuit structure.

    Attributes:
        n (int): The number of qubits.
        num_iterations (int): The number of shots sampled per execution.
        cores (int): The number of CPU threads PRISM-Q may use.
        ram_monitor (RAMMonitor): The RAM monitor to use.
        cpu_monitor (CPUMonitor): The CPU monitor to use.
        console (Console): The rich console object to use for output.
        pool (prism_q.ThreadPool): Thread pool sized to `cores`.
        circuit (prism_q.Circuit): The PRISM-Q circuit for Grover's algorithm.
        ram_csv_file (str): The name of the CSV file to save RAM usage to.
    """

    def __init__(
        self,
        n: int,
        num_iterations: int,
        cores: int,
        ram_monitor,
        cpu_monitor,
        console: Console,
        ram_csv_file: str,
    ):
        """Initialize the Runner.

        Args:
            n (int): The number of qubits.
            num_iterations (int): The number of shots sampled per execution.
            cores (int): The number of CPU threads PRISM-Q may use.
            ram_monitor (RAMMonitor): The RAM monitor to use.
            cpu_monitor (CPUMonitor): The CPU monitor to use.
            console (Console): The rich console object to use for output.
            ram_csv_file (str): The name of the CSV file to save RAM usage to.
        """
        self.n = n
        self.num_iterations = num_iterations
        self.cores = cores
        self.ram_monitor = ram_monitor
        self.cpu_monitor = cpu_monitor
        self.console = console
        self.pool = prism_q.ThreadPool(cores)
        self.circuit = self._build_circuit()
        self.ram_csv_file = ram_csv_file

    def _build_circuit(self) -> prism_q.Circuit:
        """Build the PRISM-Q circuit for Grover's algorithm.

        The oracle marks the state with every qubit set: a Z on the last qubit,
        controlled by all the others, as in the Qulacs and Qsimov
        implementations.

        Returns:
            prism_q.Circuit: The PRISM-Q circuit for Grover's algorithm.
        """
        n = self.n
        qc = CircuitBuilder(n, n)
        optimal_num_iterations = math.floor(
            math.pi / (4 * math.asin(math.sqrt(1 / 2**n)))
        )
        controls = list(range(n - 1))

        for i in range(n):
            qc.h(i)

        for _ in range(optimal_num_iterations):
            qc.mcu(Z_MATRIX, controls, n - 1)
            for i in range(n):
                qc.h(i)
                qc.x(i)
            qc.mcu(Z_MATRIX, controls, n - 1)
            for i in range(n):
                qc.x(i)
                qc.h(i)

        qc.measure_all()
        return qc.build()

    def _simulate(self):
        return (
            prism_q.simulate(self.circuit)
            .backend(BackendKind.statevector())
            .shots(self.num_iterations)
        )

    def _run_simulation(self, num_executions: int) -> list[float]:
        """Run the simulation repeatedly and return execution times.

        Args:
            num_executions (int): The number of times to run the simulation.

        Returns:
            list[float]: A list of execution times in nanoseconds.
        """
        times = []
        for _ in range(num_executions):
            t1 = time.perf_counter_ns()
            self.pool.install(self._simulate)
            t2 = time.perf_counter_ns()
            times.append(t2 - t1)
        return times

    def run(self) -> dict:
        """Run the algorithm via the shared benchmark harness."""
        from Code.utils.benchmark_base import run_benchmark

        return run_benchmark(self, self.console)
