import sqlite3
from core.vm import VM

class Database:
    def __init__(self,path):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row

    def load_vms(self, window_days=0.25):
        cursor = self.connection.cursor()
        cursor.execute(f"""
            SELECT
                vm.vmId, vm.starttime, vm.endtime,
                (SELECT core FROM vmType WHERE vmType.vmTypeId = vm.vmTypeId LIMIT 1) as core,
                (SELECT memory FROM vmType WHERE vmType.vmTypeId = vm.vmTypeId LIMIT 1) as memory
            FROM vm
            WHERE vm.endtime IS NOT NULL
              AND vm.starttime >= 0
              AND vm.starttime < {window_days}
              AND vm.endtime > vm.starttime
            ORDER BY vm.starttime
        """)
        rows = cursor.fetchall()

        vms = []
        for row in rows:
            if row['core'] is None or row['memory'] is None:
                continue
            if row['core'] <= 0 or row['memory'] <= 0:
                continue
            vm = VM(
                vm_id=row['vmId'],
                start=row['starttime'],
                end=row['endtime'],
                cores=row['core'],
                memory=row['memory']
            )
            vms.append(vm)

        return vms