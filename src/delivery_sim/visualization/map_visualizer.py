"""Vẽ bản đồ giao hàng bằng matplotlib."""

from pathlib import Path

import matplotlib.pyplot as plt

from delivery_sim.map.map_manager import MapManager


class MapVisualizer:
    """Vẽ đồ thị, kho và lộ trình."""

    def __init__(self, manager: MapManager) -> None:
        self._manager = manager #Toàn bộ khung hình 
        #Vùng tọa độ thực hiện việc vẽ các điểm, đường và nhãn.
        self._figure, self._axes = plt.subplots(figsize=(12, 8)) 

    def draw_map(self) -> None:
        # TODO 1: self._axes.clear()
        self._axes.clear()
        # TODO 2: vẽ cạnh: duyệt graph, get_neighbors, mỗi cạnh một lần
        graph = self._manager.get_graph()

        visited_edges: set[tuple[str, str]] = set()
        for location in graph:
            loc_id = location.id

            # Lấy các địa điểm hàng xóm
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


                self._axes.plot(
                    [x1, x2],
                    [y1, y2],
                    color="lightgray"
                )
                    


 
        # TODO 3: vẽ điểm thường bằng scatter, ghi ID bằng annotate
                x_coords = []
                y_coords = []

                for location in graph:
                    x_coords.append(location.x)
                    y_coords.append(location.y)


                
                # Ghi ID cho từng địa điểm
                self._axes.annotate(
                location.id,
                (location.x, location.y),
                xytext=(5, 5),
                textcoords="offset points"
                    )


        # Vẽ tất cả các điểm sau khi đã thu thập tọa độ
        self._axes.scatter(
                x_coords,
                y_coords,
                label="Địa điểm"
                    )

        # TODO 4: vẽ kho mở (marker="s") và kho đóng (marker="x")


        
        # TODO 5: set_title, set_xlabel("km"), set_aspect("equal"), legend
        raise NotImplementedError

    def save(self, path: str | Path) -> None:
        # TODO: self._figure.savefig(path, dpi=150, bbox_inches="tight")
        raise NotImplementedError

    def show(self) -> None:
        # TODO: plt.show()
        raise NotImplementedError

    def __repr__(self) -> str:
        # TODO
        raise NotImplementedError