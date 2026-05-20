import sqlite3

from core.models import VM

class Database:
    def __init__(self,path):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row #accesam coloanele ca dictionar (row[vm_id])

    def load_vms(self,limit = 10):
        #cursor = obiect care executa query uri
        cursor = self.connection.cursor()

        cursor.execute(f"""
            SELECT
                vm.vmId,
                vm.starttime,
                vm.endtime,
                (
                    SELECT core
                    FROM vmType
                    WHERE  vmType.vmTypeId = vm.vmTypeId
                    LIMIT 1
                ) as core,
                (
                SELECT memory
                from vmType
                WHERE vmType.vmTypeId = vm.vmTypeId
                LIMIT 1
                )as memory
            FROM vm
            WHERE vm.endtime IS NOT NULL
            ORDER BY vm.starttime
            LIMIT {limit}
        """)

        rows = cursor.fetchall()

#trandformam fiecare rand din db intr un obiect VM
        vms = []
        for row in rows:
            vm = VM(vm_id = row['vmId'],
                    start = row['starttime'],
                    end = row['endtime'],
                    cores = row['core'],
                    memory = row['memory']
                    )

            vms.append(vm)

        return vms



