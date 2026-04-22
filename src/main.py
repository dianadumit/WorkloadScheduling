from core.database import Database
from core.scheduler import Scheduler

def main():
    db = Database("../data/raw/packing_trace_zone_a_v1.sqlite")
    scheduler = Scheduler()
    vms = db.load_vms(limit=10)
    for vm in vms:
        # server = scheduler.schedule_firstfit(vm)
        # server = scheduler.schedule_bestfit(vm)
        server = scheduler.schedule_randomfit(vm)
        print(f"VM {vm.vm_id} -> Server {server.server_id}")
        print("Total servers: ", len(scheduler.servers))

if __name__ == "__main__":
    main()