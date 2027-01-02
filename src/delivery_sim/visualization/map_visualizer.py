"""Vẽ bản đồ giao hàng bằng matplotlib."""

from pathlib import Path

import matplotlib.pyplot as plt

from delivery_sim.logistics.dispatcher import Assignment
from delivery_sim.logistics.vehicle import Drone
from delivery_sim.map.map_manager import MapManager


class MapVisualizer:
    """Vẽ đồ thị, kho và lộ trình."""

    def __init__(self, manager: MapManager) -> None:
        self._manager = manager  # Toàn bộ khung hình
        # Vùng tọa độ thực hiện việc vẽ các điểm, đường và nhãn.
        self._figure, self._axes = plt.subplots(figsize=(12, 8))


    def draw_routes(self, assignments: list[Assignment]) -> None:
        """Vẽ tuyến của từng xe, gọi sau draw_map()"""
        for assignment in assignments:
            route = assignment.route
            stops = [route.start.id, route.depot.id]  # xe -> kho
            stops += [stop.location.id for stop in route]  # lấy, giao
            self._draw_one_path(
                stops,
                label=assignment.vehicle.vehicle_id,
                straight=isinstance(assignment.vehicle, Drone),
            )
        self._axes.legend()


    def _draw_one_path(
          self, stops: list[str], label: str, straight: bool = False
    ) -> None:
        """Vẽ một đường qua các điểm; straight=True dành cho drone."""
        graph = self._manager.get_graph()
        path = stops
        if not straight and stops:
            path = [stops[0]]
            for start, end in zip(stops, stops[1:]):
                #Bỏ điểm đầu của đoạn để không bị lặp
                path += graph.shortest_path(start, end)[1:]

        points = [graph.get_location(loc_id) for loc_id in path]
        self._axes.plot(
            [p.x for p in points],
            [p.y for p in points],
            linestyle="--" if straight else "-",
            linewidth=2,
            label=label,
        )
        self._axes.legend()

    def draw_map(self) -> None:
        #Xóa nội dung đang hiển thị để cbi vẽ bản đồ mới
        self._axes.clear()
        
        graph = self._manager.get_graph()

        visited_edges: set[tuple[str, str]] = set()
        for location in graph:
            loc_id = location.id

            #Lấy các địa điểm hàng xóm
            neighbors = graph.get_neighbors(loc_id)
            for n_id in neighbors:
                edge = (loc_id, n_id)
                reverse_edge = (n_id, loc_id)

                # Kiểm tra xem cạnh đã được vẽ chưa
                if edge in visited_edges or reverse_edge in visited_edges:
                    continue

                visited_edges.add(edge)

                # Lấy tọa độ của hai điểm
                loc1 = graph.get_location(loc_id)
                loc2 = graph.get_location(n_id)

                x1 = loc1.x
                y1 = loc1.y

                x2 = loc2.x
                y2 = loc2.y

                self._axes.plot([x1, x2], [y1, y2], color="lightgray")

    
        xs = []
        ys = []

        for location in graph:
            xs.append(location.x)
            ys.append(location.y)

        #Vẽ tất cả các điểm sau khi đã thu thập tọa độ
        self._axes.scatter(xs, ys, color="steelblue", label="Địa điểm")

        #Ghi ID cho từng địa điểm
        for loc in graph:
            self._axes.annotate(
                loc.id,
                (loc.x, loc.y),
                xytext=(5, 5),
                textcoords="offset points",
            )

       
        warehouses = self._manager.get_warehouses()  # Lấy danh sách kho
        #Tọa độ x,y của kho mở

        open_xs = []
        open_ys = []

        #Tọa độ x,y của kho đóng

        closed_xs = []
        closed_ys = []
        # Duyệt từng kho
        for warehouse in warehouses:
            location = warehouse.get_location()

            if warehouse.is_available():
                open_xs.append(location.x)
                open_ys.append(location.y)
            else:
                closed_xs.append(location.x)
                closed_ys.append(location.y)

        #Vẽ kho mở
        if len(open_xs) > 0:
            self._axes.scatter(
                open_xs,
                open_ys,
                marker="s",
                color="green",
                s=120,
                label="Kho mở",
                zorder=3,
            )

        #Vẽ kho đóng
        if len(closed_xs) > 0:
            self._axes.scatter(
                closed_xs,
                closed_ys,
                marker="x",
                color="red",
                s=120,
                label="Kho đóng",
                zorder=3,
            )

        # marker="s": hình vuông.
        # s=120: kích thước điểm.
        # zorder=3: độ ưu tiên hiển thị; kho được vẽ nổi lên trên
        # các đối tượng có zorder thấp hơn


        #Hoàn thiện giao diện
        self._axes.set_title("Bản đồ giao hàng")
        self._axes.set_xlabel("X (km)")
        self._axes.set_ylabel("Y (km)")
        self._axes.set_aspect("equal")
        self._axes.legend()

    def save(self, path: str | Path) -> None:
        """Lưu bản đồ thành ảnh"""
  
        self._figure.savefig(path, dpi=150, bbox_inches="tight")

    def show(self) -> None:
        plt.show()
        return None

    def __repr__(self) -> str:
        return f"MapVisualizer(manager={self._manager!r})"
