from loguru import logger
import heapq
from .base import BaseComponent


class PathfinderComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.tracked_entities = {}
        self.step_size = 10
        self.path_map = {}
        self.default_path_id = None
        self.connect_threshold = None
        self.algorithm = "dijkstra"
        
    def on_init(self):
        self.step_size = self.get_property("stepSize")
        if self.step_size is None and self.context:
            self.step_size = self.context.get_shared("stepSize", 10)
        if self.step_size is None:
            self.step_size = 10
        self.algorithm = self.get_property("algorithm", "dijkstra")
        self.connect_threshold = self.get_property("connectThreshold")
        if self.connect_threshold is None:
            self.connect_threshold = 0
        if self.connect_threshold is None:
            self.connect_threshold = max(self.step_size * 2, 20)

        image_source_config = self.get_property("imageSourceConfig")
        if not image_source_config and self.context:
            image_source_config = self.context.get_shared("imageSourceConfig")
        if image_source_config:
            self._load_paths(image_source_config)

        self.default_path_id = self.get_property("pathId")
        
    def _load_paths(self, config):
        paths = config.get("paths", []) if isinstance(config, dict) else []
        for path in paths:
            path_id = path.get("id")
            points = path.get("points", [])
            if path_id and points:
                flat_points = []
                for point in points:
                    flat_points.append({
                        "x": point.get("x", 0),
                        "y": point.get("y", 0),
                        "controlPoint1": point.get("controlPoint1"),
                        "controlPoint2": point.get("controlPoint2"),
                        "tags": point.get("tags"),
                        "tag": point.get("tag")
                    })
                self.path_map[path_id] = flat_points
        logger.info(f"Loaded {len(self.path_map)} paths")
        
    def _get_first_path_points(self):
        if not self.path_map:
            return []
        first_key = next(iter(self.path_map.keys()))
        return self.path_map.get(first_key, [])

    def _distance_xy(self, x1, y1, x2, y2):
        return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5

    def _get_control_point(self, point, key):
        cp = point.get(key)
        if isinstance(cp, dict):
            return (cp.get("x", 0), cp.get("y", 0))
        return None

    def _bezier_point(self, p0, p1, p2, p3, t):
        u = 1 - t
        uu = u * u
        tt = t * t
        uuu = uu * u
        ttt = tt * t
        x = (uuu * p0[0]) + (3 * uu * t * p1[0]) + (3 * u * tt * p2[0]) + (ttt * p3[0])
        y = (uuu * p0[1]) + (3 * uu * t * p1[1]) + (3 * u * tt * p2[1]) + (ttt * p3[1])
        return {"x": x, "y": y}

    def _sample_segment(self, p0, p1, p2, p3, spacing):
        length_est = self._distance_xy(p0[0], p0[1], p3[0], p3[1])
        steps = max(2, int(length_est / spacing) + 1)
        samples = []
        for i in range(steps):
            t = i / (steps - 1)
            if p1 or p2:
                cp1 = p1 if p1 else p0
                cp2 = p2 if p2 else p3
                samples.append(self._bezier_point(p0, cp1, cp2, p3, t))
            else:
                x = p0[0] + (p3[0] - p0[0]) * t
                y = p0[1] + (p3[1] - p0[1]) * t
                samples.append({"x": x, "y": y})
        return samples

    def _add_edge(self, edges, a, b, weight):
        edges[a].append((b, weight))
        edges[b].append((a, weight))

    def _normalize_tags(self, raw):
        if raw is None:
            return []
        if isinstance(raw, list):
            return [str(item).strip() for item in raw if str(item).strip()]
        text = str(raw).strip()
        if not text:
            return []
        return [text]

    def _get_endpoint_tags(self, point):
        tags = self._normalize_tags(point.get("tags"))
        if tags:
            return tags
        return self._normalize_tags(point.get("tag"))

    def _tag_match(self, a_tags, b_tags):
        if not a_tags or not b_tags:
            return False
        return bool(set(a_tags) & set(b_tags))

    def _target_tags(self, target_pos):
        if not isinstance(target_pos, dict):
            return []
        tags = self._normalize_tags(target_pos.get("tags"))
        if tags:
            return tags
        return self._normalize_tags(target_pos.get("tag"))

    def _append_point(self, points, point):
        if not points:
            points.append(point)
            return
        last = points[-1]
        if last.get("x") == point.get("x") and last.get("y") == point.get("y"):
            return
        points.append(point)

    def _move_to_endpoint(self, start_pos, end_pos):
        spacing = max(int(self.step_size or 0), 5)
        dist = self._distance_xy(start_pos["x"], start_pos["y"], end_pos["x"], end_pos["y"])
        steps = max(2, int(dist / spacing) + 1)
        points = []
        for i in range(steps):
            t = i / (steps - 1)
            x = start_pos["x"] + (end_pos["x"] - start_pos["x"]) * t
            y = start_pos["y"] + (end_pos["y"] - start_pos["y"]) * t
            self._append_point(points, {"x": x, "y": y})
        return points

    def _best_endpoint_by_tags(self, endpoints, tags):
        if not tags:
            return None
        best = None
        best_dist = float("inf")
        for endpoint in endpoints:
            if self._tag_match(endpoint["tags"], tags):
                dist = endpoint["distance_to_target"]
                if dist < best_dist:
                    best_dist = dist
                    best = endpoint
        return best

    def _nearest_endpoint(self, endpoints):
        if not endpoints:
            return None
        best = None
        best_dist = float("inf")
        for endpoint in endpoints:
            dist = endpoint["distance_to_target"]
            if dist < best_dist:
                best_dist = dist
                best = endpoint
        return best

    def _build_endpoints(self, path_ids=None):
        endpoints = []
        selected_paths = []
        if path_ids:
            for path_id in path_ids:
                if path_id in self.path_map:
                    selected_paths.append(self.path_map[path_id])
        else:
            selected_paths = list(self.path_map.values())

        for points in selected_paths:
            if len(points) < 2:
                continue
            first = points[0]
            last = points[-1]
            endpoints.append({"x": first.get("x", 0), "y": first.get("y", 0), "tags": self._get_endpoint_tags(first)})
            endpoints.append({"x": last.get("x", 0), "y": last.get("y", 0), "tags": self._get_endpoint_tags(last)})
        return endpoints

    def _build_graph(self, path_ids=None):
        nodes = []
        edges = {}
        endpoints = []
        spacing = max(int(self.step_size or 0), 5)
        epsilon = 1e-6

        def add_node(x, y, tags=None):
            idx = len(nodes)
            nodes.append({"x": x, "y": y, "tags": tags or []})
            edges[idx] = []
            return idx

        selected_paths = []
        if path_ids:
            for path_id in path_ids:
                if path_id in self.path_map:
                    selected_paths.append(self.path_map[path_id])
        else:
            selected_paths = list(self.path_map.values())

        for points in selected_paths:
            if len(points) < 2:
                continue
            first_node = None
            prev_idx = None
            for i in range(len(points) - 1):
                start = points[i]
                end = points[i + 1]
                p0 = (start.get("x", 0), start.get("y", 0))
                p3 = (end.get("x", 0), end.get("y", 0))
                p1 = self._get_control_point(start, "controlPoint2")
                p2 = self._get_control_point(end, "controlPoint1")
                samples = self._sample_segment(p0, p1, p2, p3, spacing)
                for j, sample in enumerate(samples):
                    tags = []
                    if j == 0:
                        tags = self._get_endpoint_tags(start)
                    elif j == len(samples) - 1:
                        tags = self._get_endpoint_tags(end)
                    if prev_idx is not None and j == 0:
                        last = nodes[prev_idx]
                        if self._distance_xy(last["x"], last["y"], sample["x"], sample["y"]) <= epsilon:
                            idx = prev_idx
                            if tags:
                                last["tags"] = list(set(last["tags"]) | set(tags))
                        else:
                            idx = add_node(sample["x"], sample["y"], tags)
                            weight = self._distance_xy(last["x"], last["y"], sample["x"], sample["y"])
                            self._add_edge(edges, prev_idx, idx, weight)
                    else:
                        idx = add_node(sample["x"], sample["y"], tags)
                        if prev_idx is not None:
                            last = nodes[prev_idx]
                            weight = self._distance_xy(last["x"], last["y"], sample["x"], sample["y"])
                            self._add_edge(edges, prev_idx, idx, weight)
                    if first_node is None:
                        first_node = idx
                    prev_idx = idx
            if first_node is not None and prev_idx is not None:
                endpoints.append(first_node)
                if prev_idx != first_node:
                    endpoints.append(prev_idx)

        for i in range(len(endpoints)):
            for j in range(i + 1, len(endpoints)):
                a = endpoints[i]
                b = endpoints[j]
                pa = nodes[a]
                pb = nodes[b]
                if not self._tag_match(pa.get("tags", []), pb.get("tags", [])):
                    continue
                dist = self._distance_xy(pa["x"], pa["y"], pb["x"], pb["y"])
                if dist <= self.connect_threshold:
                    self._add_edge(edges, a, b, dist)

        return nodes, edges

    def _find_nearest_node(self, nodes, pos):
        if not nodes:
            return None
        best_idx = None
        best_dist = float("inf")
        for idx, node in enumerate(nodes):
            dist = self._distance_xy(node["x"], node["y"], pos["x"], pos["y"])
            if dist < best_dist:
                best_dist = dist
                best_idx = idx
        return best_idx

    def _dijkstra(self, edges, start, goal):
        queue = [(0.0, start)]
        dist = {start: 0.0}
        prev = {}
        while queue:
            current_dist, node = heapq.heappop(queue)
            if node == goal:
                break
            if current_dist != dist.get(node):
                continue
            for neighbor, weight in edges.get(node, []):
                next_dist = current_dist + weight
                if next_dist < dist.get(neighbor, float("inf")):
                    dist[neighbor] = next_dist
                    prev[neighbor] = node
                    heapq.heappush(queue, (next_dist, neighbor))
        if goal not in dist:
            return []
        path = [goal]
        while path[-1] != start:
            path.append(prev[path[-1]])
        path.reverse()
        return path

    def _astar(self, nodes, edges, start, goal):
        open_set = [(0.0, start)]
        came_from = {}
        g_score = {start: 0.0}
        f_score = {start: self._distance_xy(nodes[start]["x"], nodes[start]["y"], nodes[goal]["x"], nodes[goal]["y"])}

        while open_set:
            _, current = heapq.heappop(open_set)
            if current == goal:
                path = [goal]
                while path[-1] in came_from:
                    path.append(came_from[path[-1]])
                path.reverse()
                return path

            for neighbor, weight in edges.get(current, []):
                tentative = g_score[current] + weight
                if tentative < g_score.get(neighbor, float("inf")):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative
                    f_score[neighbor] = tentative + self._distance_xy(nodes[neighbor]["x"], nodes[neighbor]["y"], nodes[goal]["x"], nodes[goal]["y"])
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        return []

    def _build_route_points(self, start_pos, target_pos, path_id=None):
        path_ids = [path_id] if path_id else None
        nodes, edges = self._build_graph(path_ids)
        if not nodes:
            return []
        if str(self.algorithm).lower() == "direct":
            return self._move_to_endpoint(start_pos, target_pos)
        endpoints = self._build_endpoints(path_ids)
        if not endpoints:
            return []
        target_tags = self._target_tags(target_pos)
        for endpoint in endpoints:
            endpoint["distance_to_target"] = self._distance_xy(endpoint["x"], endpoint["y"], target_pos["x"], target_pos["y"])
        chosen_endpoint = self._best_endpoint_by_tags(endpoints, target_tags)
        if not chosen_endpoint:
            chosen_endpoint = self._nearest_endpoint(endpoints)
        if not chosen_endpoint:
            return []
        start_idx = self._find_nearest_node(nodes, start_pos)
        target_idx = self._find_nearest_node(nodes, chosen_endpoint)
        if start_idx is None or target_idx is None:
            return []
        local_nodes = list(nodes)
        local_edges = {k: list(v) for k, v in edges.items()}
        start_virtual = len(local_nodes)
        local_nodes.append({"x": start_pos["x"], "y": start_pos["y"], "tags": []})
        local_edges[start_virtual] = []
        start_node = local_nodes[start_idx]
        start_dist = self._distance_xy(start_pos["x"], start_pos["y"], start_node["x"], start_node["y"])
        self._add_edge(local_edges, start_virtual, start_idx, start_dist)
        algo = str(self.algorithm).lower()
        if algo == "astar":
            path_indices = self._astar(local_nodes, local_edges, start_virtual, target_idx)
        else:
            path_indices = self._dijkstra(local_edges, start_virtual, target_idx)
        if not path_indices:
            return []
        route_points = []
        for idx in path_indices:
            self._append_point(route_points, {"x": local_nodes[idx]["x"], "y": local_nodes[idx]["y"]})
        if target_pos.get("x") is None or target_pos.get("y") is None:
            return route_points
        end_pos = {"x": target_pos["x"], "y": target_pos["y"]}
        tail = self._move_to_endpoint({"x": chosen_endpoint["x"], "y": chosen_endpoint["y"]}, end_pos)
        for point in tail[1:]:
            self._append_point(route_points, point)
        return route_points
        
    def setEntity(self, entity):
        if entity:
            target_source = self.get_property("targetSource")
            target_method = self.get_property("targetMethod")
            target_param = self.get_property("targetParam")
            path_id = self.get_property("pathId") or self.default_path_id
            
            target_pos = None
            if target_source and self.context:
                context_data = {"flightData": getattr(entity, "flight_data", {})}
                ref_config = dict(target_source) if isinstance(target_source, dict) else None
                if ref_config:
                    if target_method:
                        ref_config["method"] = target_method
                    if target_param:
                        ref_config["params"] = [target_param]
                    target_pos = self.call_ref_with_context(ref_config, context_data)
                else:
                    target_pos = None
                        
            if target_pos:
                points = []
                if self.path_map:
                    start_pos = {"x": entity.position.x, "y": entity.position.y}
                    points = self._build_route_points(start_pos, target_pos, path_id)
                if points:
                    entity.set_path(points, self.step_size)
                else:
                    entity.set_target(target_pos.get("x", 0), target_pos.get("y", 0), self.step_size)
                self.tracked_entities[entity.id] = entity
        
    def on_update(self, current_time):
        arrived_entities = []
        for entity_id, entity in self.tracked_entities.items():
            if entity.has_arrived():
                arrived_entities.append(entity_id)
                entity.add_timeline_event(current_time, "arrived", {
                    "position": entity.position.to_dict()
                })
                self.emit_event("onArrived", entity)
                
        for entity_id in arrived_entities:
            del self.tracked_entities[entity_id]

