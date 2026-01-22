from .base import Entity


class Aircraft(Entity):
    def __init__(self, entity_id, aircraft_no, flight_no, flight_data=None):
        super().__init__(entity_id, "aircraft")
        self.aircraft_no = aircraft_no
        self.flight_no = flight_no
        self.flight_data = flight_data or {}
        self.target_position = None
        self.step_size = 10
        self.is_moving = False
        self.flights_history = [flight_no]
        self.path_points = []
        self.path_index = 0
        
    def set_target(self, x, y, step_size=10):
        self.target_position = {"x": x, "y": y}
        self.step_size = step_size
        self.is_moving = True
        self.path_points = []
        self.path_index = 0

    def set_path(self, points, step_size=10):
        self.path_points = list(points) if points else []
        self.path_index = 0
        self.step_size = step_size
        if self.path_points:
            while self.path_index < len(self.path_points):
                point = self.path_points[self.path_index]
                if point.get("x", 0) != self.position.x or point.get("y", 0) != self.position.y:
                    break
                self.path_index += 1
            if self.path_index < len(self.path_points):
                point = self.path_points[self.path_index]
                self.target_position = {"x": point.get("x", 0), "y": point.get("y", 0)}
                self.is_moving = True
            else:
                self.target_position = None
                self.is_moving = False
        else:
            self.target_position = None
            self.is_moving = False
        
    def on_update(self, current_time):
        if self.is_moving and self.target_position:
            self._move_towards_target()
            self._advance_path_if_needed()

    def _advance_path_if_needed(self):
        if not self.path_points or self.is_moving:
            return
        while self.path_index < len(self.path_points) - 1:
            self.path_index += 1
            next_point = self.path_points[self.path_index]
            if next_point.get("x", 0) != self.position.x or next_point.get("y", 0) != self.position.y:
                self.target_position = {"x": next_point.get("x", 0), "y": next_point.get("y", 0)}
                self.is_moving = True
                return
        self.path_points = []
        self.target_position = None

    def _reset_path_target(self):
        if not self.path_points:
            self.target_position = None
            return
        self.path_index = min(self.path_index, len(self.path_points) - 1)
        point = self.path_points[self.path_index]
        self.target_position = {"x": point.get("x", 0), "y": point.get("y", 0)}
        self.is_moving = True

    def _move_towards_target(self):
        if not self.target_position:
            return
            
        dx = self.target_position["x"] - self.position.x
        dy = self.target_position["y"] - self.position.y
        distance = (dx ** 2 + dy ** 2) ** 0.5
        
        if distance <= self.step_size:
            self.position.x = self.target_position["x"]
            self.position.y = self.target_position["y"]
            self.is_moving = False
            if not self.path_points:
                self.target_position = None
        else:
            ratio = self.step_size / distance
            self.position.x += dx * ratio
            self.position.y += dy * ratio
            
    def has_arrived(self):
        if self.path_points:
            return not self.is_moving and self.path_index >= len(self.path_points) - 1
        return not self.is_moving and self.target_position is None
        
    def switch_flight(self, new_flight_no, new_flight_data):
        self.flight_no = new_flight_no
        self.flight_data = new_flight_data
        self.flights_history.append(new_flight_no)
        
    def get_state(self):
        state = super().get_state()
        state.update({
            "aircraftNo": self.aircraft_no,
            "flightNo": self.flight_no,
            "isMoving": self.is_moving
        })
        return state
        
    def get_timeline(self):
        timeline = super().get_timeline()
        timeline.update({
            "aircraftNo": self.aircraft_no,
            "flightsHistory": self.flights_history
        })
        return timeline

