SHORT = "short"
MEDIUM = "medium"
LONG = "long"


class DurationClassifier:

    def __init__(self, p50, p90):
        self.p50 = p50
        self.p90 = p90

    def classify(self, vm):
        duration = vm.end - vm.start
        if duration < self.p50:
            return SHORT
        elif duration < self.p90:
            return MEDIUM
        else:
            return LONG