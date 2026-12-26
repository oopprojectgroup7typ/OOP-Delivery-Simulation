"""Giao diện console cho chương trình mô phỏng giao hàng."""

from delivery_sim.simulation.clock import SimulationClock
from delivery_sim.simulation.simulator import Simulator


class ConsoleApp:
    """Quản lý menu và chạy chương trình mô phỏng."""

    def display_menu(self) -> None:
        """Hiển thị menu chính."""
        print("\n=== DELIVERY SIMULATION ===")
        print("1. Chạy thử mô phỏng (Mốc 1)")
        print("0. Thoát")

    def show_progress(self, current_time: float) -> None:
        """In thời gian hiện tại của mô phỏng."""
        print(f"  [t = {current_time:.1f} phút] Đang chạy mô phỏng...")

    def start_simulation(self) -> None:
        """Tạo và chạy thử mô phỏng trong 5 phút."""
        clock = SimulationClock(
            step_size=1.0,
            max_time=5.0,
        )

        simulator = Simulator(
            clock=clock,
            on_step=self.show_progress,
        )

        stats = simulator.run()
        print("\nKết quả mô phỏng:", stats)

    def run(self) -> None:
        """Chạy menu cho đến khi người dùng chọn thoát."""
        while True:
            self.display_menu()
            choice = input("Chọn chức năng: ").strip()

            if choice == "1":
                self.start_simulation()
            elif choice == "0":
                print("Đã thoát chương trình.")
                break
            else:
                print("Lựa chọn không hợp lệ, vui lòng chọn lại.")


if __name__ == "__main__":
    app = ConsoleApp()
    app.run()
