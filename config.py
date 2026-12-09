import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "packing_trace_zone_a_v1.sqlite")

SERVER_CORES = 4
SERVER_MEMORY = 16

IDLE_THRESHOLD = 0.014
LOAD_THRESHOLD = 0.5

BATCH_WINDOW = 0.02
WINDOW_DAYS = 1/24