from scheduler.base_scheduler import BaseScheduler
from config import LOAD_THRESHOLD, IDLE_THRESHOLD

class IdleShutdownBaseScheduler(BaseScheduler):

    def compute_global_load(self, current_time):
        active_servers = [s for s in self.servers if s.state == "active"]
        if not active_servers:
            return 0
        total = sum(s.compute_load(current_time) for s in active_servers)
        return total / len(active_servers)

    def shutdown_idle(self, current_time, idle_threshold=IDLE_THRESHOLD, load_threshold=LOAD_THRESHOLD):
        global_load = self.compute_global_load(current_time)

        for s in self.servers:
            if len([s for s in self.servers if s.state != "off"]) <= 1:
                continue
            if s.state != "idle":
                continue

            idle_time = current_time - s.last_state_change
            if idle_time > idle_threshold and global_load < load_threshold:
                s.change_state("off", current_time)